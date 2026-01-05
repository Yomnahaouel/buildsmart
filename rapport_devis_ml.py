"""
Script pour générer le rapport PDF du système de devis ML
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import os

def generate_report():
    """Génère le rapport PDF"""
    
    # Créer le document
    output_path = "Rapport_Systeme_Devis_ML.pdf"
    doc = SimpleDocTemplate(output_path, pagesize=A4, 
                           rightMargin=2*cm, leftMargin=2*cm,
                           topMargin=2*cm, bottomMargin=2*cm)
    
    # Styles
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#1e3a5f')
    )
    
    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Heading1'],
        fontSize=16,
        spaceBefore=20,
        spaceAfter=10,
        textColor=colors.HexColor('#0d9488')
    )
    
    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Heading2'],
        fontSize=13,
        spaceBefore=15,
        spaceAfter=8,
        textColor=colors.HexColor('#1e293b')
    )
    
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=8,
        leading=14
    )
    
    code_style = ParagraphStyle(
        'Code',
        parent=styles['Code'],
        fontSize=8,
        backColor=colors.HexColor('#f1f5f9'),
        leftIndent=10,
        rightIndent=10,
        spaceBefore=5,
        spaceAfter=5
    )
    
    # Contenu
    story = []
    
    # Titre
    story.append(Paragraph("Rapport Detaille", title_style))
    story.append(Paragraph("Systeme d'Estimation de Devis ML - BuildSmart", 
                          ParagraphStyle('Subtitle', parent=styles['Normal'], 
                                        fontSize=14, alignment=TA_CENTER, 
                                        textColor=colors.grey)))
    story.append(Spacer(1, 30))
    
    # Section 1
    story.append(Paragraph("1. Vue d'ensemble du systeme", h1_style))
    story.append(Paragraph(
        "Le systeme de devis utilise un <b>modele de Machine Learning</b> entraine sur des donnees "
        "tunisiennes pour predire :", body_style))
    
    predictions = [
        ["Prediction", "Description"],
        ["Cout du projet", "Minimum, moyen et maximum en TND"],
        ["Duree estimee", "En jours (basee sur le dataset)"],
        ["Nombre d'ouvriers", "Recommandation basee sur la surface"],
    ]
    
    t = Table(predictions, colWidths=[5*cm, 10*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d9488')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))
    
    # Section 2
    story.append(Paragraph("2. Le Dataset Tunisien", h1_style))
    story.append(Paragraph("2.1 Structure des donnees", h2_style))
    story.append(Paragraph(
        "Le fichier <b>tunisia_construction_data.csv</b> contient <b>500+ projets</b> avec ces colonnes :",
        body_style))
    
    dataset_cols = [
        ["Colonne", "Description", "Exemple"],
        ["gouvernorat", "Region tunisienne", "tunis, sfax, sousse"],
        ["zone", "Type de zone", "grand_tunis, cote, interieur"],
        ["type_projet", "Nature du projet", "villa, appartement, renovation"],
        ["niveau_finition", "Qualite des finitions", "economique, standard, premium, luxe"],
        ["surface", "Surface en m2", "150"],
        ["nb_etages", "Nombre d'etages", "2"],
        ["nb_pieces", "Nombre de pieces", "6"],
        ["mois_debut", "Mois de demarrage", "5 (mai)"],
        ["cout_reel", "Cout reel du projet (TARGET)", "245000 TND"],
        ["duree_jours", "Duree reelle", "65 jours"],
        ["coef_regional", "Coefficient de prix", "1.35 (Tunis)"],
    ]
    
    t = Table(dataset_cols, colWidths=[3.5*cm, 5.5*cm, 5*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))
    
    # Section 3
    story.append(Paragraph("3. Le Modele de Machine Learning", h1_style))
    story.append(Paragraph("3.1 Algorithme utilise", h2_style))
    story.append(Paragraph(
        "<b>GradientBoostingRegressor</b> de scikit-learn - un algorithme d'ensemble puissant "
        "qui combine plusieurs arbres de decision pour la regression.", body_style))
    
    story.append(Paragraph("3.2 Features (entrees du modele)", h2_style))
    story.append(Paragraph("Le modele utilise <b>8 features</b> preparees par la classe FeatureEngineering :", body_style))
    
    features = [
        ["Feature", "Description"],
        ["log(surface)", "Surface en logarithme pour reduire l'effet des grandes valeurs"],
        ["type_projet_encoded", "0-9 selon le type (villa=5, appartement=6, etc.)"],
        ["niveau_finition_encoded", "0=economique, 1=standard, 2=premium, 3=luxe"],
        ["coef_regional", "0.95 (Kasserine) a 1.35 (Tunis)"],
        ["nb_etages", "Nombre d'etages du batiment"],
        ["nb_pieces", "Nombre de pieces"],
        ["sin(mois x 2pi/12)", "Saisonnalite (encodage cyclique sinus)"],
        ["cos(mois x 2pi/12)", "Saisonnalite (encodage cyclique cosinus)"],
    ]
    
    t = Table(features, colWidths=[4*cm, 10*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d9488')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 15))
    
    story.append(Paragraph("3.3 Coefficients regionaux tunisiens", h2_style))
    
    coefs = [
        ["Gouvernorat", "Coefficient", "Impact"],
        ["Tunis", "1.35", "+35% (le plus cher)"],
        ["Ariana", "1.30", "+30%"],
        ["Sousse", "1.20", "+20%"],
        ["Sfax", "1.15", "+15%"],
        ["Kairouan", "1.00", "Prix de reference"],
        ["Kasserine", "0.95", "-5% (le moins cher)"],
    ]
    
    t = Table(coefs, colWidths=[4*cm, 3*cm, 5*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 15))
    
    story.append(Paragraph("3.4 Performance du modele", h2_style))
    perf = [
        ["Metrique", "Valeur", "Interpretation"],
        ["R2", "0.832", "Le modele explique 83.2% de la variance"],
        ["MAE", "79,165 TND", "Erreur moyenne absolue"],
    ]
    t = Table(perf, colWidths=[3*cm, 4*cm, 7*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d9488')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    
    # Page break
    story.append(PageBreak())
    
    # Section 4
    story.append(Paragraph("4. Architecture du Code", h1_style))
    story.append(Paragraph("4.1 Flux de donnees", h2_style))
    story.append(Paragraph(
        "Formulaire (7 champs) -> API Django (views.py) -> Modele ML (ml_predictor) -> "
        "Prediction (cout, duree) -> JSON Response -> Affichage Resultat", body_style))
    story.append(Spacer(1, 15))
    
    story.append(Paragraph("4.2 Fichiers impliques", h2_style))
    files = [
        ["Fichier", "Role"],
        ["homepage/forms.py", "DevisSimpleForm - Definit les 7 champs du formulaire"],
        ["homepage/views.py", "devis_simple() - Affiche le formulaire"],
        ["homepage/views.py", "api_estimation_simple() - API de prediction"],
        ["ai_module/estimator.py", "estimer_projet_construction() - Fonction principale"],
        ["ai_module/ml_predictor.py", "CostPredictor - Charge et utilise le modele ML"],
        ["homepage/templates/.../devis_simple.html", "Interface utilisateur avec AJAX"],
    ]
    t = Table(files, colWidths=[6*cm, 8*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))
    
    # Section 5
    story.append(Paragraph("5. Le Formulaire Simplifie", h1_style))
    story.append(Paragraph("5.1 Pourquoi ces 7 champs ?", h2_style))
    story.append(Paragraph(
        "Analyse du dataset : seules les colonnes qui influencent la prediction sont gardees :",
        body_style))
    
    fields_kept = [
        ["Statut", "Champ", "Raison"],
        ["GARDE", "Gouvernorat", "Donne le coefficient regional"],
        ["GARDE", "Type de projet", "Influence majeure sur le cout"],
        ["GARDE", "Surface (m2)", "Correlation 0.71 avec le cout"],
        ["GARDE", "Nombre de pieces", "Present dans le dataset"],
        ["GARDE", "Nombre d'etages", "Present dans le dataset"],
        ["GARDE", "Niveau de finition", "Coefficient multiplicateur"],
        ["GARDE", "Mois de debut", "Saisonnalite des prix"],
        ["SUPPRIME", "Nom, prenom, email, tel", "Infos contact - pas ML"],
        ["SUPPRIME", "Ville, adresse, code postal", "Redondant avec gouvernorat"],
        ["SUPPRIME", "Budget max, delai souhaite", "Contraintes utilisateur"],
    ]
    t = Table(fields_kept, colWidths=[2.5*cm, 5*cm, 6.5*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0d9488')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (0, 7), colors.HexColor('#d1fae5')),
        ('BACKGROUND', (0, 8), (0, -1), colors.HexColor('#fee2e2')),
        ('BACKGROUND', (1, 1), (-1, -1), colors.HexColor('#f8fafc')),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))
    
    # Section 6
    story.append(Paragraph("6. L'API d'Estimation", h1_style))
    story.append(Paragraph("6.1 Endpoint", h2_style))
    story.append(Paragraph(
        "GET /api/estimation-simple/?gouvernorat=tunis&type_projet=villa&surface=200&...",
        code_style))
    
    story.append(Paragraph("6.2 Reponse JSON", h2_style))
    story.append(Paragraph(
        "cout_min: 206510, cout_max: 309764, cout_moyen: 258137, "
        "duree_jours: 70, duree_mois: 2.3, nb_ouvriers: 5, confiance: 0.83, source: ml_model",
        code_style))
    story.append(Spacer(1, 20))
    
    # Section 7
    story.append(Paragraph("7. Calcul de la Duree (base sur le dataset)", h1_style))
    
    durees = [
        ["Type de projet", "Duree moyenne", "Surface moyenne"],
        ["Appartement", "22 jours", "120 m2"],
        ["Renovation", "21 jours", "80 m2"],
        ["Extension", "20 jours", "50 m2"],
        ["Commercial", "31 jours", "150 m2"],
        ["Construction neuve", "35 jours", "180 m2"],
        ["Villa", "83 jours", "280 m2"],
        ["Industriel", "94 jours", "600 m2"],
    ]
    t = Table(durees, colWidths=[5*cm, 4*cm, 4*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f59e0b')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#fef3c7')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "<b>Formule d'ajustement :</b> duree = duree_base x racine(surface / surface_reference)",
        body_style))
    story.append(Spacer(1, 20))
    
    # Section 8
    story.append(Paragraph("8. Resume des Composants", h1_style))
    
    summary = [
        ["Composant", "Fichier", "Fonction"],
        ["Dataset", "tunisia_construction_data.csv", "500+ projets tunisiens avec couts reels"],
        ["Modele ML", "cost_model.pkl", "GradientBoostingRegressor entraine"],
        ["Formulaire", "DevisSimpleForm", "7 champs bases sur le dataset"],
        ["API", "api_estimation_simple", "Recoit donnees -> retourne prediction"],
        ["Estimateur", "estimer_projet_construction", "Orchestre ML + fallback regles"],
        ["Predicteur", "CostPredictor.predict()", "Utilise le modele pour predire"],
        ["Interface", "devis_simple.html", "Formulaire + AJAX + affichage"],
    ]
    t = Table(summary, colWidths=[3*cm, 5*cm, 6*cm])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8fafc')),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 30))
    
    # Footer
    story.append(Paragraph(
        "<i>Rapport genere automatiquement - BuildSmart 2026</i>",
        ParagraphStyle('Footer', parent=styles['Normal'], 
                      fontSize=9, alignment=TA_CENTER, textColor=colors.grey)))
    
    # Build PDF
    doc.build(story)
    print(f"PDF genere : {os.path.abspath(output_path)}")
    return output_path

if __name__ == "__main__":
    generate_report()
