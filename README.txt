CETAB SARL — Site institutionnel multipage (Bootstrap 5.3 + Bootstrap Icons)

PAGES
- index.html        : accueil
- expertises.html   : domaines d'expertise
- realisations.html : études et réalisations (projets réalisés et projets à venir)
- equipe.html       : biographies et portraits des deux responsables transmis
- apropos.html      : présentation et organigramme
- faq.html          : questions fréquentes (accordéon Bootstrap)
- contact.html      : coordonnées avec icônes et formulaire ouvrant le logiciel de messagerie

DOSSIERS
- css/style.css        : habillage de marque (couleurs, thèmes clair et sombre) par-dessus Bootstrap
- js/main.js           : thème, langue, année du pied de page, formulaire, affichage des projets
- js/translations.js   : toutes les traductions de l'interface (anglais, espagnol, chinois, allemand)
- js/projects.js       : LA LISTE DES PROJETS (réalisés et à venir) — c'est le fichier à modifier
- vendor/              : Bootstrap et Bootstrap Icons, copiés en local (le site n'a pas besoin de CDN)
- images/              : logo et portraits ; images/projets/ pour les photos des projets ; images/flags/ pour les drapeaux

DÉMARRAGE
Ouvrir index.html dans un navigateur. Pour un hébergement, téléverser l'ensemble du dossier sur votre hébergeur (Vercel, Netlify ou hébergement classique).

PROJETS RÉALISÉS ET À VENIR
1. Ouvrir js/projects.js dans un éditeur de texte (Bloc-notes, VS Code...).
2. Copier le bloc d'exemple, retirer les // au début de chaque ligne, le placer entre les crochets de la liste et remplacer les valeurs.
3. status : 'done' pour un projet réalisé, 'upcoming' pour un projet à venir.
4. Facultatif : déposer une photo dans images/projets/ et indiquer son chemin dans image.
5. Enregistrer, puis téléverser de nouveau js/projects.js (et la photo) sur l'hébergement.
La page Études & réalisations affiche alors deux onglets (Projets réalisés / Projets à venir), triés du plus récent au plus ancien. Tant que la liste est vide, la page garde son message d'attente. Les titres et descriptions peuvent être écrits en français seulement, ou avec une traduction par langue (voir js/projects.js) ; si une langue manque, le français s'affiche.

THÈME CLAIR / SOMBRE
Le site s'ouvre toujours en thème clair. Le bouton lune / soleil dans l'en-tête bascule vers le thème sombre ; le choix du visiteur est ensuite mémorisé. Les couleurs de chaque thème se trouvent au début de css/style.css.

LANGUES
Le menu déroulant de l'en-tête (avec drapeaux) propose français, anglais, espagnol, chinois et allemand. Tout le contenu des pages est traduit, FAQ comprise. Le français reste la version d'origine. Pour corriger une traduction ou ajouter un texte, modifier js/translations.js : chaque entrée a pour clé le texte français exact. Les traductions sont à faire relire par des locuteurs de chaque langue avant publication.

ICÔNES
Les icônes viennent de Bootstrap Icons (SVG vectoriels, pas d'émojis). Pour en changer une, remplacer le nom dans la classe, par exemple bi-envelope. Catalogue : https://icons.getbootstrap.com

FAQ
Les questions et réponses de faq.html sont rédigées à partir des informations fournies par le cabinet. À faire valider par le CETAB, puis à compléter si besoin : copier un bloc "accordion-item" en changeant son numéro (faq-10, etc.) et ajouter la traduction dans js/translations.js.

À COMPLÉTER
Aucun projet n'a été inventé : la liste js/projects.js est vide en attendant les références confirmées par le cabinet. Le formulaire de contact prépare un courriel vers cetabbj@gmail.com ; il ne stocke pas les messages sur un serveur. Une photo de fond facultative peut être ajoutée en images/hero-landscape.jpg.
