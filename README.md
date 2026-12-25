# PFA · Diagnostic des pannes de motopompes

Projet de classification supervisée appliqué par analogie au contexte de la laverie OCP. Le modèle prédit l’une de six classes à partir d’un relevé de mesures et propose une équipe d’intervention.

**Périmètre** — AI4I 2020 est un jeu synthétique de maintenance prédictive lié à l’usinage. Les données ne proviennent pas de motopompes OCP. L’application constitue une démonstration pédagogique et ne valide pas un usage industriel réel.

## Organisation

~~~text
D:\pfa\
├── 01_exploration_donnees.ipynb
├── app/app.py
├── data/
│   ├── ai4i2020.csv
│   ├── ai4i2020_nettoye.xlsx
│   └── splits/                 # entraînement et test réservés
├── models/modele_final.joblib
├── notebooks/
│   ├── 02_modelisation.ipynb
│   ├── 03_baselines.ipynb
│   ├── 04_modeles.ipynb
│   ├── 05_evaluation.ipynb
│   └── 06_shap.ipynb
├── reports/                    # métriques, recherches et figures
├── .streamlit/config.toml     # thème de l’application
└── requirements.txt
~~~

## Installation sous Windows

Depuis PowerShell, ouvrir le dossier du projet.

~~~powershell
Set-Location D:\pfa
~~~

Si l’environnement virtuel est absent, le créer avec Python 3.10.

~~~powershell
py -3.10 -m venv .venv
~~~

Installer les dépendances et vérifier leur cohérence.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
~~~

Dans VS Code, sélectionner `.venv\Scripts\python.exe` comme interpréteur et comme noyau Jupyter.

## Lancer l’application

~~~powershell
Set-Location D:\pfa
.\.venv\Scripts\python.exe -m streamlit run app/app.py
~~~

Ouvrir l’adresse affichée dans le terminal, généralement http://localhost:8501. Le formulaire accepte le type, les deux températures en kelvins, la vitesse en tr/min, le couple en N·m et l’usure en minutes. L’application calcule les trois indicateurs dérivés et affiche le diagnostic, les scores du modèle et l’équipe suggérée.

Les scénarios préremplis permettent de tester l’interface. L’historique reste dans la session et peut être exporté en CSV. Arrêter le serveur avec Ctrl+C dans le terminal qui l’exécute.

## Ouvrir les notebooks

~~~powershell
Set-Location D:\pfa
.\.venv\Scripts\python.exe -m jupyterlab
~~~

Ouvrir les notebooks dans cet ordre pour suivre la démarche.

| Notebook | Travail |
|---|---|
| 01 | Exploration, contrôle du nettoyage, distributions et règles |
| 02 | Définition de X et y, découpage stratifié 80/20 |
| 03 | Régression logistique et KNN en validation croisée |
| 04 | Recherche de paramètres pour Random Forest, Extra Trees, SVC, XGBoost et LightGBM |
| 05 | Sélection sur la validation croisée, évaluation finale et sauvegarde |
| 06 | Explication du modèle avec SHAP sur un échantillon d’entraînement |

Les résultats exécutés sont déjà enregistrés. Le notebook 05 bloque une nouvelle évaluation si le modèle ou son bilan existe. Consulter les rapports sauvegardés pour éviter de réutiliser le test lors de réglages.

## Données et méthode

- Le fichier brut contient 10 000 lignes et 14 colonnes.
- Le nettoyage écarte 24 lignes avec plusieurs causes et 9 lignes signalant une panne sans cause. Il reste 9 967 lignes.
- Parmi les données brutes, 27 lignes présentent un désaccord entre `Machine failure` et la présence d’une cause. Les 18 lignes RNF avec `Machine failure = 0` sont conservées selon les étiquettes de cause. Ce choix doit être pris en compte dans l’interprétation.
- X contient le type encodé, cinq mesures et trois indicateurs. La cible y est `Diagnostic`. Les identifiants et les colonnes de réponse sont exclus de X.
- `DeltaT` est la différence des températures, `Puissance` vaut couple × 2π × vitesse / 60 et `Fatigue` vaut couple × usure.
- Le découpage stratifié utilise `random_state=42` et contient 7 973 lignes d’entraînement et 1 994 lignes de test.
- La validation croisée utilise cinq plis stratifiés. La mise à l’échelle est ajustée dans les pipelines. Les cinq modèles de l’étape 4 utilisent des poids de classes ou d’observations. Les baselines sont sans rééquilibrage.
- La recherche utilise une grille limitée à deux configurations par modèle. Le F1 macro sert de critère de sélection. Le test est réservé à l’évaluation finale.

La comparaison des effectifs bruts avec la documentation UCI figure dans le rapport Word. Elle reste à intégrer au notebook d’exploration.

## Résultats

### Validation croisée

| Modèle | F1 macro |
|---|---:|
| Random Forest | 65,44 % |
| XGBoost | 64,68 % |
| LightGBM | 63,39 % |
| Extra Trees | 57,44 % |
| SVC | 53,22 % |
| Régression logistique | 52,47 % |
| KNN | 42,74 % |

Les cinq modèles ont été sélectionnés sur une grille limitée. Les scores de validation ayant servi à la sélection peuvent être optimistes.

### Test final du Random Forest

| Indicateur | Valeur |
|---|---:|
| F1 macro | 66,19 % |
| Rappel macro | 71,56 % |
| Accuracy | 96,24 % |

Le rappel TWF est de 37,50 % avec une précision de 4,62 %. Le rappel RNF est nul sur quatre exemples de test. Les classes rares rendent ces estimations fragiles. L’accuracy seule reflète surtout la classe Normal.

Les détails figurent dans `reports/classification_test.csv`, `reports/confusion_test.png`, `reports/modeles_cv.csv` et `reports/baselines_comparatif.csv`. Le fichier `reports/comparatif_cv_complet.csv` rassemble les scores macro des sept modèles.

## Explicabilité et limites

Les figures SHAP et les importances par classe sont dans `reports/`. Elles décrivent les contributions au modèle sur un échantillon d’entraînement enrichi en classes rares. Elles ne démontrent pas une relation causale. Les mesures et leurs indicateurs dérivés peuvent partager leur importance.

Les relevés sont synthétiques et indépendants. Le modèle ne prédit pas un délai avant panne et ne garantit aucune détection sur des équipements réels. Les scores affichés ne sont pas des probabilités calibrées. Toute décision d’intervention doit être validée par un technicien qualifié.

## Livrables

- Notebooks exécutés et résultats dans `notebooks/` et `reports/`.
- Modèle sauvegardé dans `models/modele_final.joblib`.
- Application interactive dans `app/app.py`.
- Rapport de PFA modifiable dans reports/rapport_pfa.docx. Les diapositives de soutenance restent à préparer.


