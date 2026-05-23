const projects = [
  {
    category: "Infrastructure",
    name: "67.cloudish.space",
    status: "Broken",
    url: "http://67.cloudish.space/",
    copy: "Fastly is returning an unknown-domain error."
  },
  {
    category: "Identity",
    name: "account.cloudish.space",
    status: "Live",
    url: "https://account.cloudish.space/",
    copy: "Login and account access."
  },
  {
    category: "Builds",
    name: "betterchess.cloudish.space",
    status: "Live",
    url: "https://betterchess.cloudish.space/",
    copy: "Chess training app."
  },
  {
    category: "Builds",
    name: "blog.cloudish.space",
    status: "Live",
    url: "https://blog.cloudish.space/",
    copy: "Personal blog."
  },
  {
    category: "Study Tools",
    name: "calendar.cloudish.space",
    status: "Live",
    url: "https://calendar.cloudish.space/",
    copy: "ClassSync calendar."
  },
  {
    category: "Identity",
    name: "ishan.cloudish.space",
    status: "Live",
    url: "https://ishan.cloudish.space/",
    copy: "Personal site."
  },
  {
    category: "Study Tools",
    name: "os.cloudish.space",
    status: "Live",
    url: "https://os.cloudish.space/",
    copy: "Student OS."
  },
  {
    category: "Study Tools",
    name: "packitup.cloudish.space",
    status: "Live",
    url: "https://packitup.cloudish.space/",
    copy: "School bag planner."
  },
  {
    category: "Study Tools",
    name: "polls.cloudish.space",
    status: "Live",
    url: "https://polls.cloudish.space/",
    copy: "Class polling."
  },
  {
    category: "Builds",
    name: "property.cloudish.space",
    status: "Live",
    url: "https://property.cloudish.space/",
    copy: "Property listings."
  },
  {
    category: "Study Tools",
    name: "studyflow.cloudish.space",
    status: "Live",
    url: "https://studyflow.cloudish.space/",
    copy: "Study tracker."
  },
  {
    category: "Commerce",
    name: "testshop.cloudish.space",
    status: "Live",
    url: "https://testshop.cloudish.space/",
    copy: "T-shirt store."
  },
  {
    category: "Study Tools",
    name: "todo.cloudish.space",
    status: "Live",
    url: "https://todo.cloudish.space/",
    copy: "Weekly tasks."
  },
  {
    category: "Study Tools",
    name: "tokens.cloudish.space",
    status: "Live",
    url: "https://tokens.cloudish.space/",
    copy: "API cost tracker."
  },
  {
    category: "Infrastructure",
    name: "pragya.cloudish.space",
    status: "404",
    url: "https://pragya.cloudish.space/",
    copy: "Domain exists, app does not."
  }
];

const projectList = document.getElementById("project-list");
const projectDetail = document.getElementById("project-detail");
const categoryChips = document.getElementById("category-chips");
const projectSearch = document.getElementById("project-search");
const heroStats = document.getElementById("hero-stats");

const categories = ["All", ...new Set(projects.map((project) => project.category))];
let activeCategory = "All";
let activeProject = projects.find((project) => project.status === "Live") || projects[0];

function renderProject(project) {
  const card = document.createElement("article");
  card.className = "project-card";
  card.dataset.category = project.category;
  card.dataset.status = project.status.toLowerCase();
  card.tabIndex = 0;
  card.setAttribute("role", "button");
  card.setAttribute("aria-label", `Open ${project.name}`);
  if (project.name === activeProject.name) {
    card.classList.add("project-card--active");
  }

  card.innerHTML = `
    <div class="project-top">
      <div>
        <div class="project-name">${project.name}</div>
        <div class="project-url">${project.url}</div>
      </div>
      <span class="status">${project.status}</span>
    </div>
    <p class="project-category-label">${project.category}</p>
    <p class="project-copy">${project.copy}</p>
  `;

  card.addEventListener("click", () => {
    activeProject = project;
    render();
  });

  card.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      activeProject = project;
      render();
    }
  });

  return card;
}

function renderDetail(project) {
  projectDetail.innerHTML = `
    <div class="detail-top">
      <div>
        <p class="eyebrow">Project</p>
        <h3>${project.name}</h3>
      </div>
      <span class="status">${project.status}</span>
    </div>
    <p class="detail-copy">${project.copy}</p>
    <dl class="detail-meta">
      <div>
        <dt>Category</dt>
        <dd>${project.category}</dd>
      </div>
      <div>
        <dt>Link</dt>
        <dd><a href="${project.url}" target="_blank" rel="noreferrer">${project.url}</a></dd>
      </div>
    </dl>
    <a class="button button--solid detail-button" href="${project.url}" target="_blank" rel="noreferrer">
      Open project
    </a>
  `;
}

function renderStats(filteredProjects) {
  const live = filteredProjects.filter((project) => project.status === "Live").length;
  heroStats.innerHTML = `
    <div class="stat">
      <span>${filteredProjects.length}</span>
      <small>Visible</small>
    </div>
    <div class="stat">
      <span>${live}</span>
      <small>Working</small>
    </div>
    <div class="stat">
      <span>${categories.length - 1}</span>
      <small>Categories</small>
    </div>
  `;
}

function renderChips() {
  categoryChips.innerHTML = "";
  categories.forEach((category) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.setAttribute("aria-pressed", String(category === activeCategory));
    if (category === activeCategory) {
      chip.classList.add("chip--active");
    }
    chip.textContent = category;
    chip.addEventListener("click", () => {
      activeCategory = category;
      render();
    });
    categoryChips.appendChild(chip);
  });
}

function renderProjectList(filteredProjects) {
  projectList.innerHTML = "";
  if (!filteredProjects.length) {
    projectList.innerHTML = '<p class="empty-state">No projects match that filter.</p>';
    return;
  }

  filteredProjects.forEach((project) => projectList.appendChild(renderProject(project)));
}

function render() {
  const query = projectSearch.value.trim().toLowerCase();
  const filteredProjects = projects.filter((project) => {
    const matchesCategory = activeCategory === "All" || project.category === activeCategory;
    const haystack = `${project.name} ${project.url} ${project.copy} ${project.category}`.toLowerCase();
    const matchesQuery = !query || haystack.includes(query);
    return matchesCategory && matchesQuery;
  });

  if (!filteredProjects.some((project) => project.name === activeProject.name)) {
    activeProject = filteredProjects[0] || activeProject;
  }

  renderChips();
  renderStats(filteredProjects);
  renderProjectList(filteredProjects);
  renderDetail(activeProject);
}

projectSearch.addEventListener("input", render);
document.addEventListener("pointermove", (event) => {
  const x = (event.clientX / window.innerWidth) * 100;
  const y = (event.clientY / window.innerHeight) * 100;
  document.documentElement.style.setProperty("--mx", `${x}%`);
  document.documentElement.style.setProperty("--my", `${y}%`);
});

render();
