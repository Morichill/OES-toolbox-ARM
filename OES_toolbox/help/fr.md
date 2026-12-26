# OES Toolbox

## Installation et langue

- **Windows 11 :** choisissez **x64** pour un PC 64 bits Intel ou AMD, **ARM64** pour Windows sur Arm. Le programme d’installation fonctionne hors ligne, installe pour l’utilisateur actuel et crée des raccourcis dans le menu Démarrer. Désinstallez via **Paramètres → Applications → Applications installées**.
- **macOS :** choisissez Intel ou Apple Silicon. Ouvrez le DMG et glissez OES Toolbox dans Applications. Pour une distribution de confiance, utilisez une version notariée par Apple.
- **Linux :** choisissez `amd64` ou `arm64` sur un système compatible basé sur Debian, comme Ubuntu 24.04. Installez avec `sudo apt install ./<nom-du-fichier>.deb` et désinstallez avec `sudo apt remove oes-toolbox`.
- **x86 et ARM 32 bits :** Qt 6 et les dépendances scientifiques actuelles ne proposent pas de paquet natif pris en charge.

Choisissez la langue via **Affichage → Langue** puis relancez l’application. Ouvrez ce guide via **Aide → Guide d’utilisation** ou **F1**.

## Ouvrir et tracer un spectre

Ouvrez des fichiers ou un dossier depuis **Fichier**, ou glissez les fichiers dans l’arborescence. Sélectionnez un spectre ou développez le fichier pour choisir une acquisition ou une région d’intérêt (ROI). Le volet de gauche permet de tracer la sélection ou les éléments cochés. Le menu contextuel du graphique permet de rétablir la vue complète.

Formats pris en charge : Andor SIF/ASC, Avantes RAW8 et texte, Princeton Instruments SPE, exports Horiba, jeux NetCDF compatibles et texte délimité. Dans un fichier texte générique, placez la longueur d’onde en nm dans la première colonne, puis les intensités. Utilisez des séparateurs cohérents.

## Fond et étalonnage

Mesurez le signal d’obscurité ou de référence avec les mêmes réglages et le même échantillonnage spectral. Choisissez **Utiliser comme fond** dans l’arborescence ou ouvrez un fichier de fond distinct. Inspectez le tracé avec **Soustraire le fond**. Un signal saturé ou un fond mal apparié fausse les aires et les formes de raies.

Dans **Paramètres → Étalonnage en intensité**, ajoutez un fichier à deux colonnes : longueur d’onde en nm et sensibilité relative du spectromètre. Utilisez un point décimal et une tabulation ou virgule comme séparateur de colonnes. Corrigez la réponse instrumentale avant de comparer des raies éloignées en longueur d’onde. L’étalonnage relatif seul ne donne pas une luminance énergétique absolue.

## Raies atomiques et NIST

Dans **Identification**, entrez par exemple `H I, Ar I-III` et cliquez sur **Afficher**. Les chiffres romains indiquent le degré d’ionisation. La consultation du NIST nécessite une connexion. Comparez plusieurs raies d’une même espèce, en tenant compte des superpositions, de l’étalonnage et des longueurs d’onde dans l’air ou le vide. Les intensités relatives du NIST dépendent de la source. La superposition ETL est un modèle calculé à la température électronique indiquée.

[Aide NIST sur les raies atomiques](https://physics.nist.gov/PhysRefData/ASD/Html/lineshelp.html)

## Pics, aires de bandes et rapports

**Outils → Détecter les pics spectraux…** recherche les maxima locaux dans les mesures affichées. La proéminence est la hauteur relative au voisinage du pic. Le seuil correspond à un pourcentage de la plage d’intensité du spectre. La largeur à mi-proéminence inclut l’élargissement instrumental.

**Outils → Ajuster une raie d’émission…** ajuste un profil gaussien ou lorentzien avec une ligne de base linéaire. Zoomez sur une raie isolée, choisissez le spectre et vérifiez les bornes. Gardez du fond de chaque côté et au moins trois points dans la largeur à mi-hauteur. Comparez le profil ajusté aux mesures et examinez les résidus. Le CSV contient le centre, la hauteur au-dessus du fond, la largeur à mi-hauteur, l’aire du profil dans l’intervalle, les paramètres du fond et la RMSE. La largeur mesurée inclut l’élargissement instrumental.

**Outils → Intégrer les bandes spectrales…** intègre la bande A sur l’axe des longueurs d’onde en nm. Activez B pour obtenir A/B dans le même spectre. Définissez des fenêtres disjointes qui englobent les raies. Par défaut, la droite joignant les intensités aux bornes est soustraite. L’aire est signée et exprimée en intensité × nm. Une cellule vide indique des données incomplètes ou, pour A/B, une aire B manquante ou non positive. Exportez le tableau en CSV.

Si les bords de la bande contiennent encore de l’émission, choisissez **Droite issue des fenêtres latérales du continuum**. Réglez la largeur de chaque fenêtre et son écart à la borne la plus proche, en nm. Le logiciel moyenne l’intensité sur chaque fenêtre et relie ces moyennes aux centres des fenêtres. Choisissez des zones sans raies des deux côtés. Les réglages s’appliquent séparément autour de A et de B et figurent dans le CSV. Si une fenêtre est incomplète, l’aire correspondante reste vide.

Exemple : encadrez deux raies isolées d’un spectre d’argon avec A et B et conservez les mêmes fenêtres et réglages pour toutes les acquisitions. Comparez les rapports à réponse et acquisition comparables. L’estimation d’une température ou d’une densité nécessite un modèle validé.

**Outils → Intégrer les bandes spectrales par lot…** applique les mêmes bornes et réglages de ligne de base aux fichiers situés directement dans le dossier choisi. L’analyse utilise les données des fichiers sans les corrections du graphique principal. Le CSV contient une ligne par acquisition avec le fichier et le jeu de données. Le statut `incomplete` indique une aire impossible à calculer et `unreadable` un fichier sans spectres lisibles. Si l’aire B est nulle ou négative, A/B reste vide.

## Bandes moléculaires et continuum

Dans **Molécules**, superposez des bandes candidates ou ajustez un modèle disponible. Limitez la plage spectrale, renseignez le profil instrumental et les valeurs initiales de température rotationnelle et vibrationnelle. Comparez les positions des pics, les enveloppes et les écarts du modèle. La superposition de bandes et un profil instrumental incorrect biaisent l’ajustement.

Dans **Continuum**, ajustez une forme de corps noir à une zone dominée par le continuum, en évitant les raies intenses et la saturation. Vérifiez l’effet des filtres minimum et médian, et du décalage vertical. La température du continuum est un paramètre du modèle et peut différer des températures électronique ou moléculaire.

## Exporter, reproduire et dépanner

Utilisez **Fichier → Enregistrer les données** pour rouvrir les spectres ultérieurement. **Fichier → Exporter** propose les courbes, les tables d’identification et les résultats d’ajustement. Le menu du graphique permet l’export sous forme d’image ou de fichier vectoriel. Conservez les mesures brutes, le fond, la réponse instrumentale, les fenêtres, les réglages et la version.

Si le tracé est vide, vérifiez le mode de sélection et développez l’arborescence. Si l’aire manque, vérifiez la plage mesurée et les points manquants. Si NIST échoue, vérifiez l’ion et la connexion. Joignez la version, l’architecture, les étapes et un exemple partageable à tout signalement.

[Signaler un problème](https://github.com/Morichill/OES-toolbox-ARM/issues)
