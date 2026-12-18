"""Export Excel / PDF du catalogue produits depuis la page de gestion des produits."""
from io import BytesIO

from openpyxl import load_workbook
from pypdf import PdfReader

import app as A


def noms_excel(r):
    ws = load_workbook(BytesIO(r.data)).active
    entetes = [c.value for c in ws[4]]
    return entetes, [dict(zip(entetes, [c.value for c in ligne])) for ligne in ws.iter_rows(min_row=5) if ligne[0].value]


def test_export_excel_contient_stock_prix_et_filtres(admin, produit, sfx):
    p = produit('Karité', 2500, 7.5, 1200)
    nom = f'Karité {sfx}'
    r = admin.get('/admin/produits/export?format=excel&filtre=tous')
    assert r.status_code == 200 and 'spreadsheetml' in r.headers['Content-Type'] and '.xlsx' in r.headers['Content-Disposition']
    entetes, lignes = noms_excel(r)
    ligne = next(l for l in lignes if l['Produit'] == nom)
    assert ligne['Stock'] == 7.5 and ligne['Prix de vente (FCFA)'] == 2500 and ligne["Prix d'achat (FCFA)"] == 1200
    A.exe("UPDATE produits SET actif=0 WHERE id=?", (p,))
    assert nom not in [l['Produit'] for l in noms_excel(admin.get('/admin/produits/export?format=excel&filtre=actifs'))[1]]
    assert nom in [l['Produit'] for l in noms_excel(admin.get('/admin/produits/export?format=excel&filtre=inactifs'))[1]]
    A.exe("UPDATE produits SET actif=1, stock=0 WHERE id=?", (p,))
    assert nom in [l['Produit'] for l in noms_excel(admin.get('/admin/produits/export?format=excel&rupture=1'))[1]]


def test_export_pdf(admin, produit, sfx):
    produit('Beurre', 1800, 30, 900)
    r = admin.get('/admin/produits/export?format=pdf')
    assert r.data[:4] == b'%PDF' and '.pdf' in r.headers['Content-Disposition']
    pdf = PdfReader(BytesIO(r.data))
    assert 'Prix d\'achat' in ' '.join(p.extract_text() for p in pdf.pages)          # l'admin voit le prix d'achat
    assert f'Beurre {sfx}' in ' '.join(p.extract_text() for p in pdf.pages)
    assert all(float(p.mediabox.height) > float(p.mediabox.width) for p in pdf.pages)


def test_prix_achat_cache_sans_la_permission(admin, produit, monkeypatch):
    produit('Savon', 700, 10, 400)
    monkeypatch.setattr(A, 'peut_voir_prix_achat', lambda: False)
    import exports_produits
    monkeypatch.setattr(exports_produits, 'peut_voir_prix_achat', lambda: False)
    entetes, _ = noms_excel(admin.get('/admin/produits/export?format=excel'))
    assert "Prix d'achat (FCFA)" not in entetes and 'Marge unitaire (FCFA)' not in entetes
    pdf = PdfReader(BytesIO(admin.get('/admin/produits/export?format=pdf').data))
    assert "Prix d'achat" not in ' '.join(p.extract_text() for p in pdf.pages)


def test_boutons_sur_la_page_et_acces_refuse_sans_session(admin):
    html = admin.get('/admin/produits?filtre=tous').get_data(as_text=True)
    assert 'Exporter en Excel' in html and 'Exporter en PDF' in html and '/admin/produits/export?format=pdf&amp;filtre=tous' in html.replace('&filtre', '&amp;filtre')
    c = A.app.test_client()
    assert c.get('/admin/produits/export?format=excel').status_code in (301, 302)


def _entetes_pdf(r):
    return ' '.join(p.extract_text() for p in PdfReader(BytesIO(r.data)).pages)


def test_choix_du_contenu_excel(admin, produit, sfx):
    produit('Gomme', 450, 12, 200)
    nom = f'Gomme {sfx}'
    noms, _ = noms_excel(admin.get('/admin/produits/export?format=excel&contenu=noms'))
    assert noms == ['Produit']                                                   # produits seuls
    vente, lignes = noms_excel(admin.get('/admin/produits/export?format=excel&contenu=vente'))
    assert vente == ['Produit', 'Prix de vente (FCFA)'] and next(l for l in lignes if l['Produit'] == nom)['Prix de vente (FCFA)'] == 450
    achat, lignes = noms_excel(admin.get('/admin/produits/export?format=excel&contenu=achat'))
    assert achat == ['Produit', 'Prix de vente (FCFA)', "Prix d'achat (FCFA)", 'Marge unitaire (FCFA)']
    ligne = next(l for l in lignes if l['Produit'] == nom)
    assert ligne["Prix d'achat (FCFA)"] == 200 and ligne['Marge unitaire (FCFA)'] == 250
    complet, _ = noms_excel(admin.get('/admin/produits/export?format=excel'))
    assert 'Stock' in complet and "Prix d'achat (FCFA)" in complet                # défaut inchangé


def test_choix_du_contenu_pdf(admin, produit, sfx):
    produit('Crayon', 300, 20, 120)
    texte_noms = _entetes_pdf(admin.get('/admin/produits/export?format=pdf&contenu=noms'))
    assert f'Crayon {sfx}' in texte_noms and 'Prix de vente' not in texte_noms and 'Stock' not in texte_noms
    texte_vente = _entetes_pdf(admin.get('/admin/produits/export?format=pdf&contenu=vente'))
    assert 'Prix de vente' in texte_vente and "Prix d'achat" not in texte_vente
    r = admin.get('/admin/produits/export?format=pdf&contenu=achat')
    assert "Prix d'achat" in _entetes_pdf(r) and 'prix_achat' in r.headers['Content-Disposition']


def test_prix_achat_demande_sans_permission_donne_les_prix_de_vente(admin, produit, monkeypatch):
    produit('Règle', 250, 5, 100)
    import exports_produits
    monkeypatch.setattr(exports_produits, 'peut_voir_prix_achat', lambda: False)
    entetes, _ = noms_excel(admin.get('/admin/produits/export?format=excel&contenu=achat'))
    assert entetes == ['Produit', 'Prix de vente (FCFA)']
    assert "Prix d'achat" not in _entetes_pdf(admin.get('/admin/produits/export?format=pdf&contenu=achat'))


def test_fenetre_de_choix_sur_la_page(admin):
    html = admin.get('/admin/produits').get_data(as_text=True)
    assert 'dlg-export' in html and 'value="noms"' in html and 'value="vente"' in html and 'value="achat"' in html
