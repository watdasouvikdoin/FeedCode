function renderGreeting(container, params) {
  const name = params.get("name") || "guest";
  container.innerHTML = "<h1>Welcome back, " + name + "!</h1>";
}

renderGreeting(document.getElementById("app"), new URLSearchParams(window.location.search));
