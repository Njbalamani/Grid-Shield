(function () {
  "use strict";

  function readData() {
    var element = document.getElementById("gridshield-data");
    if (!element) return {};
    try {
      return JSON.parse(element.textContent || "{}");
    } catch (error) {
      return {};
    }
  }

  function animateInterface() {
    if (!window.gsap) return;
    gsap.from(".topbar", { opacity: 0, y: -12, duration: 0.55, ease: "power2.out" });
    gsap.to(".animate-in", { opacity: 1, y: 0, duration: 0.7, stagger: 0.08, ease: "power3.out" });
    gsap.from(".panel", { opacity: 0, y: 16, duration: 0.6, stagger: 0.05, delay: 0.15, ease: "power2.out" });
  }

  function formatLabel(value) {
    if (!value) return "";
    var date = new Date(value);
    if (isNaN(date.getTime())) return String(value);
    return date.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  }

  function chartDefaults() {
    if (!window.Chart) return null;
    Chart.defaults.color = "#8495a9";
    Chart.defaults.font.family = "Segoe UI, Inter, sans-serif";
    return {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { labels: { boxWidth: 10, boxHeight: 10 } } },
      scales: {
        x: { grid: { color: "rgba(180,199,224,0.07)" } },
        y: { grid: { color: "rgba(180,199,224,0.07)" }, beginAtZero: true }
      }
    };
  }

  function buildCharts(data) {
    if (!window.Chart) return;
    var options = chartDefaults();
    if (!options) return;

    var sensorCanvas = document.getElementById("sensorTrendChart");
    if (sensorCanvas && data.sensor_trend && data.sensor_trend.length) {
      new Chart(sensorCanvas, {
        type: "line",
        data: {
          labels: data.sensor_trend.map(function (item) { return formatLabel(item.hour); }),
          datasets: [{
            label: "Temperature average",
            data: data.sensor_trend.map(function (item) { return item.average; }),
            borderColor: "#d8b66b",
            backgroundColor: "rgba(216,182,107,0.12)",
            borderWidth: 2,
            fill: true,
            tension: 0.35,
            pointRadius: 2
          }]
        },
        options: options
      });
    }

    var healthCanvas = document.getElementById("healthChart");
    if (healthCanvas && data.device_health && data.device_health.length) {
      new Chart(healthCanvas, {
        type: "doughnut",
        data: {
          labels: data.device_health.map(function (item) { return item.health_status; }),
          datasets: [{
            data: data.device_health.map(function (item) { return item.count; }),
            backgroundColor: ["#4bd6a0", "#ffb35c", "#ff6b7a", "#8495a9", "#5fc7ff"],
            borderWidth: 0
          }]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } }
      });
    }

    var findingCanvas = document.getElementById("findingChart");
    if (findingCanvas && data.findings_by_kind && data.findings_by_kind.length) {
      new Chart(findingCanvas, {
        type: "bar",
        data: {
          labels: data.findings_by_kind.map(function (item) { return item.kind; }),
          datasets: [{
            label: "Findings",
            data: data.findings_by_kind.map(function (item) { return item.count; }),
            backgroundColor: "rgba(95,199,255,0.55)",
            borderColor: "#5fc7ff",
            borderWidth: 1
          }]
        },
        options: options
      });
    }
  }

  function healthColor(health) {
    if (health === "healthy") return 0x4bd6a0;
    if (health === "warning") return 0xffb35c;
    if (health === "critical") return 0xff6b7a;
    if (health === "offline") return 0x8495a9;
    return 0x5fc7ff;
  }

  function buildFacility(data) {
    var container = document.getElementById("facility-3d");
    if (!container || !window.THREE) return;

    var scene = new THREE.Scene();
    var camera = new THREE.PerspectiveCamera(52, container.clientWidth / Math.max(container.clientHeight, 1), 0.1, 1000);
    camera.position.set(18, 14, 22);
    camera.lookAt(0, 0, 0);

    var renderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch (error) {
      return;
    }
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    container.appendChild(renderer.domElement);

    scene.add(new THREE.AmbientLight(0xbcd4ff, 0.7));
    var keyLight = new THREE.DirectionalLight(0xf2d99a, 1.2);
    keyLight.position.set(8, 14, 10);
    scene.add(keyLight);

    var grid = new THREE.GridHelper(46, 23, 0x2b425c, 0x142438);
    grid.position.y = -3.2;
    scene.add(grid);

    var graph = data.asset_graph || { nodes: [], edges: [] };
    var nodeMap = {};
    var objects = [];

    graph.nodes.forEach(function (node, index) {
      var geometry = new THREE.BoxGeometry(1.6, 1.6, 1.6);
      var material = new THREE.MeshStandardMaterial({
        color: healthColor(node.health),
        emissive: healthColor(node.health),
        emissiveIntensity: 0.28,
        metalness: 0.65,
        roughness: 0.28
      });
      var mesh = new THREE.Mesh(geometry, material);
      mesh.position.set(node.x || (index % 6) * 3.4 - 8.5, node.y || 0, node.z || Math.floor(index / 6) * 3.4 - 5.1);
      mesh.userData = { baseY: mesh.position.y, offset: index * 0.7, node: node };
      scene.add(mesh);
      nodeMap[node.id] = mesh;
      objects.push(mesh);
    });

    graph.edges.forEach(function (edge) {
      var source = nodeMap[edge.source];
      var target = nodeMap[edge.target];
      if (!source || !target) return;
      var points = [source.position.clone(), target.position.clone()];
      var lineGeometry = new THREE.BufferGeometry().setFromPoints(points);
      var lineMaterial = new THREE.LineBasicMaterial({ color: 0xd8b66b, transparent: true, opacity: 0.45 });
      scene.add(new THREE.Line(lineGeometry, lineMaterial));
    });

    var pointer = { x: 0, y: 0 };
    container.addEventListener("pointermove", function (event) {
      var rect = container.getBoundingClientRect();
      pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
    });

    function render(time) {
      objects.forEach(function (mesh) {
        mesh.position.y = mesh.userData.baseY + Math.sin(time * 0.0015 + mesh.userData.offset) * 0.22;
        mesh.rotation.y += 0.0025;
      });
      camera.position.x += (pointer.x * 4 + 18 - camera.position.x) * 0.02;
      camera.position.y += (pointer.y * 3 + 14 - camera.position.y) * 0.02;
      camera.lookAt(0, 0, 0);
      renderer.render(scene, camera);
      requestAnimationFrame(render);
    }
    requestAnimationFrame(render);

    window.addEventListener("resize", function () {
      if (!container.clientWidth) return;
      camera.aspect = container.clientWidth / Math.max(container.clientHeight, 1);
      camera.updateProjectionMatrix();
      renderer.setSize(container.clientWidth, container.clientHeight);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    var data = readData();
    animateInterface();
    buildCharts(data);
    buildFacility(data);
  });
})();
