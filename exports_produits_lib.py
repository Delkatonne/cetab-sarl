# ════════════════════════════════════════════════════════
# exports_produits_lib.py — fabrication du catalogue produits en Excel et en PDF (A4 portrait)
# Aucune dépendance à Flask ni à la base : testable seul (voir tests_exports_produits.py).
# La route (qui lit la base) est dans exports_produits.py.
# Prix d'achat, marge et valeur du stock à l'achat : seulement si `details` est vrai (permission « prix d'achat »).
# ════════════════════════════════════════════════════════
import io
from datetime import datetime
from xml.sax.saxutils import escape as _esc

from exports_stock_lib import fq, txt_excel


def construire_lignes(produits):
    """produits : [(id, nom, prix, stock, stock_min, unite, categorie, rayon, code_barre, code_balance, actif, prix_achat, boutique)]"""
    lignes = []
    for (_id, nom, prix, stock, stock_min, unite, categorie, rayon, code_barre, code_balance, actif, prix_achat, boutique) in produits:
        prix, stock, prix_achat = float(prix or 0), float(stock or 0), float(prix_achat or 0)
        lignes.append({
            'nom': nom or '', 'categorie': categorie or '', 'rayon': rayon or '', 'unite': unite or '',
            'stock': stock, 'stock_min': stock_min, 'prix': prix, 'prix_achat': prix_achat,
            'valeur': prix * stock if stock > 0 else 0, 'valeur_achat': prix_achat * stock if stock > 0 else 0,
            'marge': (prix - prix_achat) if prix_achat > 0 else None,
            'code_barre': code_barre or '', 'code_balance': code_balance or '', 'actif': bool(actif), 'boutique': boutique or '',
        })
    return lignes


def totaux(lignes):
    return {'nb': len(lignes), 'nb_inactifs': sum(1 for l in lignes if not l['actif']),
            'nb_ruptures': sum(1 for l in lignes if l['actif'] and l['stock'] <= 0),
            'valeur': sum(l['valeur'] for l in lignes), 'valeur_achat': sum(l['valeur_achat'] for l in lignes)}


# (titre, clé, largeur Excel, largeur PDF en cm, aligné à droite, réservé au prix d'achat, seulement Excel, seulement vue consolidée)
CONTENUS = {'noms': ('nom', 'boutique'),
            'vente': ('nom', 'boutique', 'prix'),
            'achat': ('nom', 'boutique', 'prix', 'prix_achat', 'marge'),
            'complet': None}          # None = toutes les colonnes
TITRES_CONTENU = {'noms': 'Liste des produits', 'vente': 'Liste des produits avec prix de vente',
                  'achat': "Liste des produits avec prix de vente et prix d'achat"}


def contenu_valide(contenu, details):
    """Choix de l'utilisateur ramené à un contenu possible : sans la permission « prix d'achat », on retombe sur les prix de vente."""
    contenu = contenu if contenu in CONTENUS else 'complet'
    return 'vente' if contenu == 'achat' and not details else contenu


def _colonnes(details, avec_boutique, pour_pdf, contenu='complet'):
    cols = [
        ('Produit', 'nom', 34, 5.0, False, False, False, False),
        ('Boutique', 'boutique', 18, 2.2, False, False, False, True),
        ('Catégorie', 'categorie', 18, 2.6, False, False, False, False),
        ('Rayon', 'rayon', 14, 1.8, False, False, True, False),
        ('Stock', 'stock', 11, 2.0, True, False, False, False),
        ('Stock min.', 'stock_min', 11, 1.5, True, False, False, False),
        ('Prix de vente (FCFA)', 'prix', 15, 2.3, True, False, False, False),
        ("Prix d'achat (FCFA)", 'prix_achat', 15, 2.3, True, True, False, False),
        ('Marge unitaire (FCFA)', 'marge', 15, 2.3, True, True, True, False),
        ('Valeur du stock à la vente (FCFA)', 'valeur', 18, 2.6, True, False, False, False),
        ("Valeur du stock à l'achat (FCFA)", 'valeur_achat', 18, 2.6, True, True, True, False),
        ('Code-barres', 'code_barre', 16, 2.8, False, False, True, False),
        ('Code balance', 'code_balance', 12, 1.8, False, False, True, False),
        ('État', 'etat', 10, 1.6, False, False, True, False),
    ]
    sortie = []
    retenues = CONTENUS.get(contenu)
    for titre, cle, lx, lp, droite, achat, seul_excel, seul_conso in cols:
        if retenues is not None and cle not in retenues:
            continue
        if achat and not details:
            continue
        if seul_excel and pour_pdf and not (contenu == 'achat' and cle == 'marge'):
            continue
        if seul_conso and not avec_boutique:
            continue
        sortie.append((titre, cle, lx, lp, droite))
    return sortie


def _valeur_excel(l, cle):
    if cle == 'stock':
        return l['stock']
    if cle == 'stock_min':
        return l['stock_min'] if l['stock_min'] is not None else ''
    if cle in ('prix', 'prix_achat', 'valeur', 'valeur_achat'):
        return round(l[cle]) if cle in ('valeur', 'valeur_achat') else (round(l[cle], 2) if l[cle] else (0 if cle == 'prix' else ''))
    if cle == 'marge':
        return round(l['marge'], 2) if l['marge'] is not None else ''
    if cle == 'etat':
        return 'Actif' if l['actif'] else 'Inactif'
    return txt_excel(l.get(cle))


def construire_excel(lignes, boutique_nom, titre='Catalogue des produits', details=False, avec_boutique=False, contenu='complet'):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    cols = _colonnes(details, avec_boutique, pour_pdf=False, contenu=contenu)
    avec_stock = any(c[1] == 'stock' for c in cols)
    t = totaux(lignes)
    wb = Workbook()
    ws = wb.active
    ws.title = 'Produits'
    ws.cell(row=1, column=1, value=f"HITNA — {titre}").font = Font(bold=True, size=14)
    ws.cell(row=2, column=1, value=f"{txt_excel(boutique_nom)} — au {datetime.now().strftime('%d/%m/%Y à %H:%M')} — {t['nb']} produit(s)")
    ent = 4
    fond = PatternFill(start_color='1E3C72', end_color='1E3C72', fill_type='solid')
    for i, (libelle, _cle, larg, _lp, _d) in enumerate(cols, 1):
        c = ws.cell(row=ent, column=i, value=libelle)
        c.font = Font(color='FFFFFF', bold=True)
        c.fill = fond
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        ws.column_dimensions[get_column_letter(i)].width = larg
    ws.row_dimensions[ent].height = 32
    for r, l in enumerate(lignes, ent + 1):
        for i, (_lib, cle, _lx, _lp, droite) in enumerate(cols, 1):
            cell = ws.cell(row=r, column=i, value=_valeur_excel(l, cle))
            if cle in ('prix', 'prix_achat', 'marge', 'valeur', 'valeur_achat'):
                cell.number_format = '#,##0'
            if cle == 'stock':
                cell.number_format = '#,##0.###'
            if cle in ('nom', 'etat') and not l['actif']:
                cell.font = Font(color='888888', italic=True)
            if cle in ('nom', 'stock') and avec_stock and l['actif'] and l['stock'] <= 0:
                cell.font = Font(color='C0392B', bold=True)
    fin = ent + len(lignes)
    if lignes:
        ligne_total = fin + 2
        ws.cell(row=ligne_total, column=1, value='TOTAL').font = Font(bold=True)
        for i, (_lib, cle, _lx, _lp, _d) in enumerate(cols, 1):
            if cle in ('valeur', 'valeur_achat'):
                c = ws.cell(row=ligne_total, column=i, value=round(t[cle]))
                c.font = Font(bold=True)
                c.number_format = '#,##0'
        ws.freeze_panes = ws.cell(row=ent + 1, column=2)
        ws.auto_filter.ref = f"A{ent}:{get_column_letter(len(cols))}{fin}"
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def _texte_pdf(l, cle):
    v = l.get(cle)
    if cle == 'stock':
        return fq(v) + (f" {_esc(l['unite'])}" if l['unite'] else '')
    if cle == 'stock_min':
        return fq(v) if v is not None else ''
    if cle in ('prix', 'prix_achat', 'valeur', 'valeur_achat', 'marge'):
        return f"{int(round(float(v))):,}".replace(',', ' ') if v else ('0' if cle in ('prix', 'valeur') else '')
    return _esc(str(v or ''))


def construire_pdf(lignes, boutique_nom, titre='Catalogue des produits', details=False, avec_boutique=False, contenu='complet'):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

    cols = _colonnes(details, avec_boutique, pour_pdf=True, contenu=contenu)
    avec_stock = any(c[1] == 'stock' for c in cols)
    total_cm = sum(c[3] for c in cols)
    facteur = ((A4[0] / cm) - 3.0) / total_cm if total_cm else 1          # toujours portrait : les colonnes s'adaptent
    styles = getSampleStyleSheet()
    cellule = ParagraphStyle('cel', parent=styles['Normal'], fontSize=8, leading=9.5)
    droite = ParagraphStyle('cel_d', parent=cellule, alignment=2)
    entete = ParagraphStyle('ent', parent=cellule, textColor=colors.white, fontName='Helvetica-Bold', fontSize=7.5, leading=9)
    t = totaux(lignes)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm, bottomMargin=1.8 * cm, title=titre)
    fmt = lambda v: f"{int(round(v)):,}".replace(',', ' ')
    resume = f"<b>{t['nb']}</b> produit(s)"
    if avec_stock and t['nb_ruptures']:
        resume += f" dont <b>{t['nb_ruptures']}</b> en rupture"
    if t['nb_inactifs']:
        resume += f" — <b>{t['nb_inactifs']}</b> inactif(s)"
    if avec_stock:
        resume += f" — valeur du stock à la vente : <b>{fmt(t['valeur'])} FCFA</b>"
        if details:
            resume += f" — à l'achat : <b>{fmt(t['valeur_achat'])} FCFA</b>"
    elements = [Paragraph(f"HITNA — {_esc(titre)}", styles['Title']),
                Paragraph(f"{_esc(boutique_nom)} — au {datetime.now().strftime('%d/%m/%Y à %H:%M')}", styles['Normal']),
                Paragraph(resume, styles['Normal']), Spacer(1, 10)]
    if not lignes:
        elements.append(Paragraph('Aucun produit à exporter.', styles['Normal']))
    else:
        data = [[Paragraph(c[0], entete) for c in cols]]
        for l in lignes:
            ligne = []
            for c in cols:
                texte = _texte_pdf(l, c[1])
                if c[1] == 'nom' and not l['actif']:
                    texte = f'<font color="#888888"><i>{texte} (inactif)</i></font>'
                elif c[1] in ('nom', 'stock') and avec_stock and l['actif'] and l['stock'] <= 0:
                    texte = f'<font color="#b71c1c"><b>{texte}</b></font>'
                ligne.append(Paragraph(texte, droite if c[4] else cellule))
            data.append(ligne)
        table = Table(data, colWidths=[c[3] * facteur * cm for c in cols], repeatRows=1)
        table.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3C72')),
                                   ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#c8cdd6')),
                                   ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                                   ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f4f6fa')])]))
        elements.append(table)

    def pied(canvas, d):
        canvas.setFont('Helvetica', 7.5)
        canvas.setFillGray(0.5)
        canvas.drawRightString(A4[0] - 1.5 * cm, 1.0 * cm, f"Page {d.page}")
        canvas.drawString(1.5 * cm, 1.0 * cm, 'HITNA — catalogue des produits')
    doc.build(elements, onFirstPage=pied, onLaterPages=pied)
    buf.seek(0)
    return buf
