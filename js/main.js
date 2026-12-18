/*
 * CETAB SARL — comportements du site
 * (le menu mobile et la FAQ sont gérés par Bootstrap)
 *   1. Thème clair / sombre
 *   2. Changement de langue (dictionnaire dans js/translations.js)
 *   3. Année du pied de page
 *   4. Formulaire de contact (ouvre la messagerie de l'utilisateur)
 *   5. Projets réalisés / à venir (données dans js/projects.js)
 */

const LANGUAGE_KEY = "cetab-language";
const THEME_KEY = "cetab-theme";
const TRANSLATED_ATTRIBUTES = ["placeholder", "aria-label", "alt"];

/* ---------- Petits utilitaires ---------- */

function normalize(text) {
  return text.replace(/\s+/g, " ").trim();
}

function readStorage(key) {
  try {
    return localStorage.getItem(key);
  } catch (error) {
    return null;
  }
}

function writeStorage(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch (error) {
    /* stockage indisponible : on ignore */
  }
}

/* ---------- 1. Thème clair / sombre ---------- */

const themeButton = document.getElementById("theme-toggle");

function applyTheme(theme) {
  document.documentElement.setAttribute("data-bs-theme", theme);
  writeStorage(THEME_KEY, theme);
}

if (themeButton) {
  themeButton.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-bs-theme");
    applyTheme(current === "dark" ? "light" : "dark");
  });
}

/* ---------- 2. Langues ---------- */

let currentLanguage = "fr";
const languageItems = document.querySelectorAll("[data-lang]");
const languageFlag = document.getElementById("language-flag");
const languageLabel = document.getElementById("language-label");

// Met à jour le bouton du menu (drapeau + nom) et l'élément coché de la liste.
function updateLanguageMenu(language) {
  languageItems.forEach((item) => {
    const isCurrent = item.dataset.lang === language;
    item.classList.toggle("active", isCurrent);
    if (isCurrent) {
      languageFlag.setAttribute(
        "src",
        item.querySelector("img").getAttribute("src"),
      );
      languageLabel.textContent = item.textContent.trim();
    }
  });
}

// Traduit un texte français (retourne le texte d'origine si aucune traduction n'existe).
function t(frenchText) {
  if (currentLanguage === "fr") return frenchText;
  const entry = TRANSLATIONS[frenchText];
  return (entry && entry[currentLanguage]) || frenchText;
}

// Repère, une seule fois, tous les textes et attributs à traduire.
const textNodes = [];
const attributeTargets = [];

function collectTranslatables() {
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let node;
  while ((node = walker.nextNode())) {
    const tag = node.parentElement.tagName;
    if (tag === "SCRIPT" || tag === "STYLE") continue;
    const key = normalize(node.textContent);
    if (key && TRANSLATIONS[key]) {
      textNodes.push({
        node: node,
        key: key,
        before: node.textContent.match(/^\s*/)[0],
        after: node.textContent.match(/\s*$/)[0],
      });
    }
  }

  document.querySelectorAll("*").forEach((element) => {
    TRANSLATED_ATTRIBUTES.forEach((attribute) => {
      const value = element.getAttribute(attribute);
      if (value && TRANSLATIONS[normalize(value)]) {
        attributeTargets.push({
          element: element,
          attribute: attribute,
          key: normalize(value),
        });
      }
    });
  });
}

const frenchTitle = document.title;
const descriptionMeta = document.querySelector('meta[name="description"]');
const frenchDescription = descriptionMeta
  ? normalize(descriptionMeta.content)
  : "";

function applyLanguage(language) {
  currentLanguage = language;
  document.documentElement.lang = language;
  writeStorage(LANGUAGE_KEY, language);
  updateLanguageMenu(language);

  textNodes.forEach((item) => {
    item.node.textContent = item.before + t(item.key) + item.after;
  });

  attributeTargets.forEach((item) => {
    item.element.setAttribute(item.attribute, t(item.key));
  });

  // Titre de l'onglet : "Page | CETAB SARL" — chaque partie est traduite séparément.
  document.title = normalize(frenchTitle).split(" | ").map(t).join(" | ");

  if (descriptionMeta) descriptionMeta.content = t(frenchDescription);

  document.dispatchEvent(new Event("cetab-language"));
}

collectTranslatables();

languageItems.forEach((item) => {
  item.addEventListener("click", () => applyLanguage(item.dataset.lang));
});

const savedLanguage = readStorage(LANGUAGE_KEY);
if (
  savedLanguage &&
  savedLanguage !== "fr" &&
  document.querySelector('[data-lang="' + savedLanguage + '"]')
) {
  applyLanguage(savedLanguage);
}

/* ---------- 3. Année du pied de page ---------- */

const yearElement = document.getElementById("year");
if (yearElement) yearElement.textContent = new Date().getFullYear();

/* ---------- 4. Formulaire de contact ---------- */

const contactForm = document.getElementById("contact-form");

if (contactForm) {
  contactForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const data = new FormData(contactForm);

    const subject = encodeURIComponent(data.get("subject"));
    const body = encodeURIComponent(
      t("Nom :") +
        " " +
        data.get("name") +
        "\n" +
        t("E-mail :") +
        " " +
        data.get("email") +
        "\n\n" +
        data.get("message"),
    );

    document.getElementById("form-status").textContent = t(
      "Ouverture de votre application de messagerie…",
    );
    window.location.href =
      "mailto:cetabbj@gmail.com?subject=" + subject + "&body=" + body;
  });
}

/* ---------- 5. Projets (page Études & réalisations) ---------- */

const projectList = document.getElementById("project-list");
let projectFilter = "done";

// Un champ peut être un texte simple (français) ou un objet { fr: '...', en: '...' }.
function field(value) {
  if (value && typeof value === "object")
    return value[currentLanguage] || value.fr || "";
  return value || "";
}

function element(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text) el.textContent = text;
  return el;
}

function metaLine(iconName, text) {
  const li = element("li", "d-flex align-items-start gap-2");
  li.appendChild(element("i", "bi bi-" + iconName));
  li.appendChild(element("span", "", text));
  return li;
}

function buildProjectCard(project) {
  const column = element("div", "col-md-6 col-lg-4");
  const card = element("article", "card project-card h-100");
  column.appendChild(card);

  if (project.image) {
    const image = element("img", "card-img-top project-image");
    image.src = project.image;
    image.alt = field(project.title);
    image.loading = "lazy";
    card.appendChild(image);
  }

  const body = element("div", "card-body p-4");
  card.appendChild(body);

  const top = element(
    "div",
    "d-flex justify-content-between align-items-center mb-3",
  );
  top.appendChild(
    element(
      "span",
      "badge project-badge " + project.status,
      t(project.status === "upcoming" ? "À venir" : "Réalisé"),
    ),
  );
  if (project.year)
    top.appendChild(
      element("span", "small text-secondary", String(project.year)),
    );
  body.appendChild(top);

  body.appendChild(element("h3", "h5", field(project.title)));
  if (project.description)
    body.appendChild(
      element("p", "small text-secondary", field(project.description)),
    );

  const meta = element("ul", "list-unstyled small project-meta mb-0");
  if (project.location)
    meta.appendChild(metaLine("geo-alt", field(project.location)));
  if (project.client)
    meta.appendChild(metaLine("building", field(project.client)));
  if (meta.children.length) body.appendChild(meta);

  return column;
}

function renderProjects() {
  if (!projectList) return;
  const all = typeof PROJECTS !== "undefined" ? PROJECTS : [];
  const shown = all
    .filter((project) => project.status === projectFilter)
    .sort((a, b) => (b.year || 0) - (a.year || 0));

  document.getElementById("projects-empty").hidden = all.length > 0;
  document.getElementById("project-tabs").hidden = all.length === 0;
  document.getElementById("project-none").hidden =
    all.length === 0 || shown.length > 0;
  projectList.replaceChildren(...shown.map(buildProjectCard));
}

if (projectList) {
  document.querySelectorAll("#project-tabs [data-filter]").forEach((button) => {
    button.addEventListener("click", () => {
      projectFilter = button.dataset.filter;
      document.querySelectorAll("#project-tabs .nav-link").forEach((tab) => {
        tab.classList.toggle("active", tab === button);
      });
      renderProjects();
    });
  });
  document.addEventListener("cetab-language", renderProjects);
  renderProjects();
}
