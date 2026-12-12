/*
 * CETAB SARL — comportements du site
 *   1. Thème clair / sombre
 *   2. Changement de langue (dictionnaire dans js/translations.js)
 *   3. Menu mobile
 *   4. Année du pied de page
 *   5. Formulaire de contact (ouvre la messagerie de l'utilisateur)
 */

const LANGUAGE_KEY = 'cetab-language';
const THEME_KEY = 'cetab-theme';
const TRANSLATED_ATTRIBUTES = ['placeholder', 'aria-label', 'alt'];

/* ---------- Petits utilitaires ---------- */

function normalize(text) {
  return text.replace(/\s+/g, ' ').trim();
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

const themeButton = document.getElementById('theme-toggle');

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  writeStorage(THEME_KEY, theme);
}

if (themeButton) {
  themeButton.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme');
    applyTheme(current === 'dark' ? 'light' : 'dark');
  });
}

/* ---------- 2. Langues ---------- */

let currentLanguage = 'fr';
const languageSelect = document.getElementById('language-select');

// Traduit un texte français (retourne le texte d'origine si aucune traduction n'existe).
function t(frenchText) {
  if (currentLanguage === 'fr') return frenchText;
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
    if (tag === 'SCRIPT' || tag === 'STYLE') continue;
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

  document.querySelectorAll('*').forEach((element) => {
    TRANSLATED_ATTRIBUTES.forEach((attribute) => {
      const value = element.getAttribute(attribute);
      if (value && TRANSLATIONS[normalize(value)]) {
        attributeTargets.push({ element: element, attribute: attribute, key: normalize(value) });
      }
    });
  });
}

const frenchTitle = document.title;
const descriptionMeta = document.querySelector('meta[name="description"]');
const frenchDescription = descriptionMeta ? normalize(descriptionMeta.content) : '';

function applyLanguage(language) {
  currentLanguage = language;
  document.documentElement.lang = language;
  writeStorage(LANGUAGE_KEY, language);
  if (languageSelect) languageSelect.value = language;

  textNodes.forEach((item) => {
    item.node.textContent = item.before + t(item.key) + item.after;
  });

  attributeTargets.forEach((item) => {
    item.element.setAttribute(item.attribute, t(item.key));
  });

  // Titre de l'onglet : "Page | CETAB SARL" — chaque partie est traduite séparément.
  document.title = normalize(frenchTitle).split(' | ').map(t).join(' | ');

  if (descriptionMeta) descriptionMeta.content = t(frenchDescription);
}

collectTranslatables();

if (languageSelect) {
  languageSelect.addEventListener('change', () => applyLanguage(languageSelect.value));
  const savedLanguage = readStorage(LANGUAGE_KEY);
  if (savedLanguage && savedLanguage !== 'fr' && languageSelect.querySelector('option[value="' + savedLanguage + '"]')) {
    applyLanguage(savedLanguage);
  }
}

/* ---------- 3. Menu mobile ---------- */

const menuToggle = document.querySelector('.menu-toggle');
const mainNav = document.querySelector('.main-nav');

if (menuToggle && mainNav) {
  menuToggle.addEventListener('click', () => {
    const isOpen = mainNav.classList.toggle('open');
    menuToggle.setAttribute('aria-expanded', String(isOpen));
  });

  mainNav.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => mainNav.classList.remove('open'));
  });
}

/* ---------- 4. Année du pied de page ---------- */

const yearElement = document.getElementById('year');
if (yearElement) yearElement.textContent = new Date().getFullYear();

/* ---------- 5. Formulaire de contact ---------- */

const contactForm = document.getElementById('contact-form');

if (contactForm) {
  contactForm.addEventListener('submit', (event) => {
    event.preventDefault();
    const data = new FormData(contactForm);

    const subject = encodeURIComponent(data.get('subject'));
    const body = encodeURIComponent(
      t('Nom :') + ' ' + data.get('name') + '\n' +
      t('E-mail :') + ' ' + data.get('email') + '\n\n' +
      data.get('message')
    );

    document.getElementById('form-status').textContent = t('Ouverture de votre application de messagerie…');
    window.location.href = 'mailto:cetabbj@gmail.com?subject=' + subject + '&body=' + body;
  });
}
