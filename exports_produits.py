# ════════════════════════════════════════════════════════
# exports_produits.py — export du catalogue produits (nom, catégorie, stock, prix…) en Excel ou en PDF
# Chargé par app.py avec : import exports_produits
#   /admin/produits/export?format=excel|pdf&filtre=actifs|inactifs|tous[&rupture=1][&contenu=noms|vente|achat|complet]
#   contenu : noms = produits seuls ; vente = + prix de vente ; achat = + prix de vente et prix d'achat (permission requise) ; complet (défaut) = tout.
# Mêmes filtres et mêmes droits que la page « Gestion des produits » ; le prix d'achat, la marge et la valeur
# du stock à l'achat ne sont fournis qu'avec la permission « prix d'achat ».
# ════════════════════════════════════════════════════════
from datetime import datetime
import re

from flask import request, redirect, flash, send_file

import exports_produits_lib as lib
from app import app, qall, q1, acces_gestion, boutique_active, peut_voir_prix_achat


@app.route('/admin/produits/export')
def produits_export():
    if not acces_gestion():
        return redirect('/login')
    filtre = request.args.get('filtre', 'actifs')
    if filtre not in ('actifs', 'inactifs', 'tous'):
        filtre = 'actifs'
    rupture = request.args.get('rupture') == '1'
    format_ = 'pdf' if request.args.get('format') == 'pdf' else 'excel'
    try:
        bid = boutique_active()
        conditions, params = ["COALESCE(p.supprime, 0) = 0"], []
        if filtre == 'actifs':
            conditions.append("COALESCE(p.actif, 1) = 1")
        elif filtre == 'inactifs':
            conditions.append("COALESCE(p.actif, 1) = 0")
        if rupture:
            conditions.append("p.stock <= 0")
        if bid is not None:
            conditions.append("p.boutique_id = ?")
            params.append(bid)
        produits = qall(f'''SELECT p.id, p.nom, p.prix, COALESCE(p.stock, 0), p.stock_min, COALESCE(u.symbole, ''),
                                   COALESCE(c.nom, ''), COALESCE(p.rayon, ''), COALESCE(p.code_barre, ''), COALESCE(p.code_balance, ''),
                                   COALESCE(p.actif, 1), COALESCE(p.prix_achat, 0), COALESCE(b.nom, '')
                            FROM produits p
                            LEFT JOIN unites_mesure u ON u.id = p.unite_id
                            LEFT JOIN categories_produits c ON c.id = p.categorie_id
                            LEFT JOIN boutiques b ON b.id = p.boutique_id
                            WHERE {' AND '.join(conditions)}
                            ORDER BY LOWER(p.nom)''', tuple(params))
        if bid is not None:
            r = q1("SELECT nom FROM boutiques WHERE id=?", (bid,))
            boutique_nom = r[0] if r else ''
        else:
            boutique_nom = 'Toutes les boutiques'
        titre = {'actifs': 'Catalogue des produits', 'inactifs': 'Produits inactifs', 'tous': 'Catalogue complet (actifs et inactifs)'}[filtre]
        if rupture:
            titre = 'Produits en rupture de stock'
        lignes = lib.construire_lignes(produits)
        details, avec_boutique = peut_voir_prix_achat(), bid is None
        contenu = lib.contenu_valide(request.args.get('contenu', 'complet'), details)
        if contenu != 'complet' and not rupture:
            titre = lib.TITRES_CONTENU[contenu] + (' (inactifs)' if filtre == 'inactifs' else '')
        suffixe = {'noms': '_noms', 'vente': '_prix_vente', 'achat': '_prix_achat', 'complet': ''}[contenu]
        base = 'Produits_' + (re.sub(r'[^A-Za-z0-9]+', '_', boutique_nom).strip('_') or 'boutique') + suffixe + '_' + datetime.now().strftime('%Y-%m-%d')
        if format_ == 'pdf':
            return send_file(lib.construire_pdf(lignes, boutique_nom, titre, details, avec_boutique, contenu),
                             as_attachment=True, download_name=base + '.pdf', mimetype='application/pdf')
        return send_file(lib.construire_excel(lignes, boutique_nom, titre, details, avec_boutique, contenu),
                         as_attachment=True, download_name=base + '.xlsx',
                         mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    except Exception as e:
        print(f"❌ Erreur produits_export: {e}")
        flash("❌ Erreur lors de l'export des produits")
        return redirect('/admin/produits')
