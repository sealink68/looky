/* config.js – settings, ALL user-facing texts (NL + FR), file-type groups and the search glossary. */
"use strict";
window.LK = window.LK || {};
LK.CFG = {
  APP: "Looky",
  VERSION: 13,
  URL: "https://sealink68.github.io/looky/",
  INDEX: "looky-index.json",         // one combined file for ESC + ESA
  LIB: "TechTip",                    // handle key for the synced library root (folder name varies)
  UPLOAD: ["General", "Upload"],     // General/Upload/looky-index.json inside the TechTip library
  INDEX_WEB: "https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/General/Upload/looky-index.json",
  SUBDIR: "projecten",               // ESC_tool working folder: projecten/<Family>/<Dossier>/
  CONTAINERS: ["projecten", "projects", "projets", "projekte", "dossiers"], // normalised; "projecten-like" folders
  /* Folders to index under the picked TechTip root. A string is one top-level folder.
     An object may set a nested path (segments) and optional:true to skip a missing folder without failing.
     source defaults to "techtip"; use another source to give it its own filter. */
  SHARES: [
    "ESC_Share",
    "ESA_Share",
    { name: "param", path: ["General", "Upload", "projecten", "param"], optional: true, source: "param" }
  ],
  /* SharePoint TechTip folders. Key = index entry share name, matched case-insensitive and
     tolerant of "-"/" "/"_" (ESC-Share = ESC_Share). Unknown share -> no SharePoint button.
     Local sync (techs sync the library, including General, themselves). The folder is named
     TechTip - Documenten on every PC, because it follows the SharePoint library name:
     %USERPROFILE%\dormakaba Group\TechTip - Documenten\General\Upload\looky-index.json */
  SHAREPOINT: {
    "ESC_Share": "https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/ESC_Share",
    "ESA_Share": "https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/ESA_Share",
    "param": "https://dorma.sharepoint.com/sites/TechTip/Shared%20Documents/General/Upload/projecten/param"
  },
  /* Egnyte sources. Each item is picked once; the folder name must match exactly.
     web is index.do#storage/files/1/<path>?p= plus encoded relative segments.
     Manuals web is verified (folder view, Joachim 29/11). AAS web is UNVERIFIED (same pattern).
     A file opens its parent folder. drive is the Z: prefix for the clipboard.
     id "egnyte" and key "Egnyte" keep already stored manuals indexes and folder handles. */
  EGNYTE: [
    {
      id: "egnyte",
      key: "Egnyte",
      folder: "AA- HANDLEIDINGEN - MANUELS",
      web: "https://dormakabaint.egnyte.com/app/index.do#storage/files/1/Shared/BEBGS/Services/TECHNICAL%20SUPPORT/AA-%20HANDLEIDINGEN%20-%20MANUELS",
      drive: "Z:\\Shared\\BEBGS\\Services\\TECHNICAL SUPPORT\\AA- HANDLEIDINGEN - MANUELS",
      labelKey: "egnytePick",
      tagKey: "egnyteTag",
      domId: "btnEgnyte",
      verified: true
    },
    {
      id: "egnyte-aas",
      key: "EgnyteAAS",
      folder: "AAS",
      web: "https://dormakabaint.egnyte.com/app/index.do#storage/files/1/Shared/DEENN/Tecdocu/AAS",
      drive: "Z:\\Shared\\DEENN\\Tecdocu\\AAS",
      labelKey: "egnyteAas",
      tagKey: "egnyteAas",
      domId: "btnEgnyteAas",
      verified: false
    }
  ],
  MAX_RESULTS: 300,
  /* Automatic change check. Only the PC where Beheer has "Deze PC is de index-PC" on.
     REINDEX_MS: how often, and also on window focus. REINDEX_SLOW_MS: a scan at least
     this long postpones the next check by REINDEX_BACKOFF_MS. */
  REINDEX_MS: 5 * 60 * 1000,
  REINDEX_SLOW_MS: 60 * 1000,
  REINDEX_BACKOFF_MS: 15 * 60 * 1000,
  /* SHA-256 hex of "dk-apps-gate:" + the trimmed code. A browser latch, not real security. */
  accessHash: "c501cc5bc08c04549037c86cfb1a344305446ff5e5fcd1801f8ae7d14b216b59",
  /* hidden, Office locks, cloud-sync temps, and Windows junk — not real share files */
  SKIP: /^(?:~\$|\.|desktop\.ini$|thumbs\.db$)|(?:\.tmp(?:\.drivedownload|\.driveupload)?$)/i
};
LK.EXT = {
  param: [".xml", ".prd", ".dat", ".kmc", ".eep", ".mot"],
  office: [".pdf", ".doc", ".docx", ".docm", ".dot", ".dotx", ".xls", ".xlsx", ".xlsm", ".xlsb", ".csv", ".ppt", ".pptx",
    ".pptm", ".pps", ".ppsx", ".odt", ".ods", ".odp", ".rtf", ".txt", ".vsd", ".vsdx", ".one", ".msg"]
};
/* Typical extensions per sub-model. Add a line to extend.
   The key is matched ignoring case, spaces, dashes and underscores (TPB M04 = TPB-M04).
   Optional "Family/Model" limits the default to that family; a bare model id applies to every family. */
LK.MODEL_EXT = {
  "Kerberos/TPB-M04": [".kmc", ".eep"]
};
/* Glossary: each line is one concept; a typed term matching any word also matches all the others (NL/FR/EN/DE).
   Matching is case- and accent-insensitive. Add lines freely. */
LK.GLOSSARY = [
  ["deur", "porte", "door", "tür", "tuer"],
  ["schuifdeur", "porte coulissante", "sliding door", "schiebetür", "schiebetuer"],
  ["draaideur", "porte tournante", "revolving door", "karusselltür", "drehtür"],
  ["draaivleugeldeur", "porte battante", "swing door", "drehflügeltür"],
  ["motor", "moteur", "motor", "antrieb"],
  ["besturing", "commande", "controller", "steuerung", "sturing"],
  ["parameter", "paramètre", "parameter", "parameters", "paramètres", "param"],
  ["firmware", "micrologiciel", "software", "logiciel"],
  ["handleiding", "manuel", "manual", "handbuch", "gebruiksaanwijzing", "mode d'emploi"],
  ["schema", "schéma", "diagram", "schaltplan", "bedradingsschema", "wiring"],
  ["installatie", "installation", "montage", "assembly"],
  ["onderhoud", "entretien", "maintenance", "wartung"],
  ["offerte", "offre", "devis", "quote", "angebot"],
  ["tekening", "plan", "dessin", "drawing", "zeichnung"],
  ["certificaat", "certificat", "certificate", "zertifikat", "attest"],
  ["poort", "portique", "gate", "tor", "portillon"],
  ["tourniquet", "draaihek", "turnstile", "drehkreuz", "tripod"],
  ["sensor", "capteur", "sensor", "detector", "détecteur", "melder"],
  ["voeding", "alimentation", "power supply", "netzteil"],
  ["rapport", "verslag", "report", "bericht"],
  ["foto", "photo", "picture", "bild"],
  ["klant", "client", "customer", "kunde"]
];
LK.T = {
  nl: {
    title: "Looky", sub: "Bestanden zoeken in ESC_Share / ESA_Share", offline: "Offline", help: "Help", close: "Sluiten",
    idxH: "Indexen", idxNone: "Nog geen index geladen. PC: ‘Index bijwerken’. iPhone/iPad: ‘Index laden’ en kies looky-index.json in TechTip/General/Upload.",
    idxUpdate: "🔄 Index bijwerken", idxLoad: "📂 Index laden (looky-index.json)", idxRenew: "🔓 Toegang toestaan: {s}",
    idxInfo: "{s}: {n} bestanden – index van {d}", idxUse: "Gebruiken", idxDel: "Verwijderen",
    idxBusy: "Bezig met scannen… {n} bestanden", idxDone: "Index geschreven: General\\Upload\\{f}. {n} bestanden geïndexeerd, {k} overgeslagen.",
    idxSum: "{n} bestanden geïndexeerd, {k} overgeslagen.",
    idxWriteErr: "Index gemaakt maar niet kunnen schrijven: {e}", idxErr: "Fout: {e}", idxBad: "Dit is geen geldig looky-index.json-bestand.",
    idxBadRoot: "De gekozen map ‘{name}’ wordt niet gebruikt. Kies de bibliotheek ‘TechTip - Documenten’.",
    admin: "Beheer",
    autoReindex: "Automatisch bijwerken",
    indexPc: "Deze PC is de index-PC",
    autoChanged: "Wijziging gevonden, index bijgewerkt",
    gateTitle: "Looky",
    gateText: "Geef de toegangscode om Looky te openen.",
    gateLabel: "Toegangscode",
    gatePh: "Code",
    gateOpen: "Openen",
    gateBad: "Code niet juist.",
    gateLock: "Vergrendelen",
    autoGrant: "Toegang nodig",
    autoNeed: "Toegang tot de TechTip-map is nodig. Tik één keer op ‘Toegang nodig’.",
    autoNoFolder: "Geen TechTip-map. De laatst geladen index blijft beschikbaar.",
    autoKeep: "Index niet gevonden in de map. De laatst geladen index blijft beschikbaar.",
    autoLoaded: "Index gelezen uit de map ({n} bestanden).",
    idxLoaded: "Index geladen: {s} ({n} bestanden, {d}).", idxOld: "Let op: index ouder dan 30 dagen.",
    noFs: "Index bijwerken kan enkel op een PC in Google Chrome of Edge.",
    egnytePick: "Egnyte Handleidingen", egnyteAas: "Egnyte AAS", egnyteCancel: "Annuleren", egnyteTag: "Egnyte",
    egnyteOpen: "Map openen in Egnyte", egnyteBusy: "Egnyte scannen… {n} bestanden",
    egnyteDone: "Egnyte: {n} bestanden geïndexeerd, {k} overgeslagen.",
    egnyteNoLib: "Egnyte: {n} bestanden in Looky. Koppel TechTip om looky-index.json mee te schrijven.",
    egnyteCancelled: "Egnyte-scan geannuleerd. TechTip-resultaten blijven beschikbaar.",
    egnyteBad: "De gekozen map heet ‘{got}’. Kies exact ‘{expect}’.",
    srcAll: "Alles", srcTech: "TechTip", srcEgnyte: "Egnyte", srcParam: "Param",
    idxSkipFolder: "Map {s} niet gevonden, overgeslagen.",
    q: "Zoeken", phQ: "familie, model, dossier, klant…", ftype: "Bestandstype",
    tAll: "Alle", tParam: "Parameter/Firmware", tOffice: "Office",
    search: "Zoeken", clear: "Wissen", results: "{n} resultaten", resultsMax: "{n} resultaten (eerste {m} getoond)", noRes: "Geen resultaten.",
    open: "Openen", download: "Downloaden", copy: "Pad kopiëren", sharepoint: "Openen in SharePoint", copied: "Gekopieerd!", needPc: "Openen: zoek dit pad in de gesynchroniseerde TechTip-map.",
    notFound: "Bestand niet gevonden (index verouderd?).",
    tocHint: "gevonden in inhoudstafel",
    techData: "Tech-gegevens", techNone: "Geen TechTip-setup", techClear: "Wissen",
    techName: "Naam", techMail: "E-mail", techPc: "PC", techPath: "Pad", techKind: "Type", techDate: "Setupdatum",
    helpTxt: [
      "## Zoeken",
      "• Eén zoekveld. Elk woord moet voorkomen in familie, model, dossier, klant, pad of de inhoudstafel. Hoofdletters, spaties, streepjes en underscores maken niet uit (ES 200 = ES200). Terwijl je typt verschijnen families en modellen uit de index.",
      "• Een PDF-inhoudstafel telt mee, de rest van de tekst niet. Zo’n resultaat staat lager en toont ‘gevonden in inhoudstafel’.",
      "• Een model met standaard-extensies (bv. Kerberos TPB-M04 → .kmc en .eep) vinkt die meteen aan. Geen vinkjes = alle types. ‘Wissen’ leegt het veld en haalt alle vinkjes weg.",
      "• ‘Parameter/Firmware’ of ‘Office’ toont alleen de vinkjes van die groep (allemaal aan). Nog eens klikken vouwt ze dicht. ‘Alle’ toont weer alle types.",
      "• Vrije tekst vindt ook vertalingen: ‘deur’ vindt ook ‘porte’, ‘door’, ‘Tür’. Hoofdletters en accenten maken niet uit.",
      "• Resultaten: nieuwste eerst, terwijl je typt.",
      "## Index (PC)",
      "1. Synchroniseer eerst zelf de SharePoint-bibliotheek TechTip, inclusief de map General. Op elke pc heet de lokale map ‘TechTip - Documenten’ (onder dormakaba Group), dezelfde naam ongeacht de taal van Windows.",
      "2. Bij het openen leest Looky looky-index.json uit de gekozen map. Voor ‘TechTip - Documenten’ is dat General\\Upload. Kies je General, dan leest Looky de map Upload. Kies je Upload, dan leest Looky het bestand daar rechtstreeks. Vraagt de browser om toegang, tik dan één keer op ‘Toegang nodig’ (die knop blijft zichtbaar). Lukt het laden niet, dan blijft de vorige index staan. Aantallen, datum en meldingen over de index, en ‘Index bijwerken’, zie je pas als je ‘Beheer’ aanzet. ‘Egnyte Handleidingen’ blijft altijd zichtbaar.",
      "3. Looky scant ESC_Share en ESA_Share en schrijft één gezamenlijke index naar General\\Upload\\looky-index.json. In ESC_Share en ESA_Share zelf wordt niets geschreven.",
      "• Tijdelijke synchronisatiebestanden (.tmp, .tmp.drivedownload, .tmp.driveupload, ~$) en bestanden die tijdens het synchroniseren verdwijnen, worden overgeslagen. De index wordt toch geschreven.",
      "4. Op de PC kan je resultaten rechtstreeks openen of downloaden.",
      "• ‘Openen in SharePoint’ (alle toestellen) opent het bestand in de browser; dit vraagt internet en toegang tot TechTip.",
      "• Egnyte Handleidingen: kies één keer de map ‘AA- HANDLEIDINGEN - MANUELS’. Alleen namen worden geïndexeerd (geen bestandsinhoud). ‘Map openen in Egnyte’ opent de map van het bestand in de browser (login nodig). ‘Pad kopiëren’ zet het exacte Z:-pad op het klembord.",
      "• Egnyte AAS: kies één keer de map ‘AAS’ (Z:\\Shared\\DEENN\\Tecdocu\\AAS). Zelfde werking: alleen namen, ‘Map openen in Egnyte’ en ‘Pad kopiëren’. De web-link volgt hetzelfde patroon en is nog niet gecontroleerd.",
      "• Paramtool: ‘Index bijwerken’ neemt ook General\\Upload\\projecten\\param mee (bron Param: Familie_Submodel_Dossier_datum). Ontbreekt die map, dan gaat het scannen gewoon verder.",
      "• Alleen de index-PC werkt de index automatisch bij. Zet onder Beheer ‘Deze PC is de index-PC’ aan (uit op elk toestel tot je het daar aanzet). ‘Automatisch bijwerken’ staat aan. Looky vergelijkt dan om de 5 minuten, en wanneer het venster weer actief wordt, de al toegestane mappen ESC_Share, ESA_Share, Param, Egnyte Handleidingen en Egnyte AAS: aantal bestanden, namen, wijzigingsdatum en grootte. Geen nieuwe toestemmingsvraag. Bij een wijziging dezelfde bijwerking als ‘Index bijwerken’, en Beheer toont ‘Wijziging gevonden, index bijgewerkt’. Andere pc’s en iPhones doen dit niet. ‘Index bijwerken’ onder Beheer blijft daar wel mogelijk.",
      "• Looky vraagt eerst een toegangscode. ‘Vergrendelen’ in de balk toont dat scherm opnieuw. Dit houdt anderen op deze browser tegen; het is geen echte beveiliging.",
      "• Inhoudstafel bijwerken: op de PC tools\\scan.ps1 draaien (PowerShell). De eerste keer is traag; daarna alleen gewijzigde PDF’s. Laad daarna de index opnieuw.",
      "• Tech-gegevens onderaan deze help komen van het TechTip-setupscript. ‘Wissen’ verwijdert ze alleen uit deze browser. Het pad is de verwachte TechTip-map; Looky heeft het niet nodig om te werken.",
      "## iPhone / iPad",
      "1. Eenmalig: installeer de Microsoft OneDrive-app en meld aan met het dormakaba-account. Zet in de app Bestanden (Fichiers) OneDrive aan als locatie: Bladeren (Parcourir) > … > Wijzig (Modifier) > OneDrive aan.",
      "2. Tik ‘📂 Index laden’ (Charger l'index).",
      "3. Kies OneDrive > TechTip (onder Gedeeld/Bibliotheken – Partagé/Bibliothèques) > General > Upload > looky-index.json. Niet in ESC_Share of ESA_Share.",
      "4. De index blijft op het toestel en zoeken werkt offline. ‘Openen in SharePoint’ (Ouvrir dans SharePoint) heeft internet nodig.",
      "5. Laad de index af en toe opnieuw. Looky waarschuwt als hij ouder is dan 30 dagen.",
      "## Offline",
      "• Open Looky één keer met internet (of installeer: Chrome-installatie-icoon / Safari → Deel → Zet op beginscherm). Daarna werkt alles offline."
    ]
  },
  fr: {
    title: "Looky", sub: "Rechercher des fichiers dans ESC_Share / ESA_Share", offline: "Hors ligne", help: "Aide", close: "Fermer",
    idxH: "Index", idxNone: "Aucun index chargé. PC : « Mettre à jour l'index ». iPhone/iPad : « Charger l'index » et choisissez looky-index.json dans TechTip/General/Upload.",
    idxUpdate: "🔄 Mettre à jour l'index", idxLoad: "📂 Charger l'index (looky-index.json)", idxRenew: "🔓 Autoriser l'accès : {s}",
    idxInfo: "{s} : {n} fichiers – index du {d}", idxUse: "Utiliser", idxDel: "Supprimer",
    idxBusy: "Analyse en cours… {n} fichiers", idxDone: "Index écrit : General\\Upload\\{f}. {n} fichiers indexés, {k} ignorés.",
    idxSum: "{n} fichiers indexés, {k} ignorés.",
    idxWriteErr: "Index créé mais impossible de l'écrire : {e}", idxErr: "Erreur : {e}", idxBad: "Ce n'est pas un fichier looky-index.json valide.",
    idxBadRoot: "Le dossier choisi « {name} » n'est pas utilisé. Choisissez la bibliothèque « TechTip - Documenten ».",
    admin: "Gestion",
    autoReindex: "Mise à jour automatique",
    indexPc: "Ce PC est le PC d'index",
    autoChanged: "Modification trouvée, index mis à jour",
    gateTitle: "Looky",
    gateText: "Entrez le code d'accès pour ouvrir Looky.",
    gateLabel: "Code d'accès",
    gatePh: "Code",
    gateOpen: "Ouvrir",
    gateBad: "Code incorrect.",
    gateLock: "Verrouiller",
    autoGrant: "Accès requis",
    autoNeed: "L'accès au dossier TechTip est requis. Touchez une fois « Accès requis ».",
    autoNoFolder: "Pas de dossier TechTip. Le dernier index chargé reste disponible.",
    autoKeep: "Index introuvable dans le dossier. Le dernier index chargé reste disponible.",
    autoLoaded: "Index lu dans le dossier ({n} fichiers).",
    idxLoaded: "Index chargé : {s} ({n} fichiers, {d}).", idxOld: "Attention : index de plus de 30 jours.",
    noFs: "La mise à jour de l'index n'est possible que sur PC dans Google Chrome ou Edge.",
    egnytePick: "Manuels Egnyte", egnyteAas: "Egnyte AAS", egnyteCancel: "Annuler", egnyteTag: "Egnyte",
    egnyteOpen: "Ouvrir le dossier dans Egnyte", egnyteBusy: "Analyse Egnyte… {n} fichiers",
    egnyteDone: "Egnyte : {n} fichiers indexés, {k} ignorés.",
    egnyteNoLib: "Egnyte : {n} fichiers dans Looky. Reliez TechTip pour écrire looky-index.json.",
    egnyteCancelled: "Analyse Egnyte annulée. Les résultats TechTip restent disponibles.",
    egnyteBad: "Le dossier choisi s'appelle « {got} ». Choisissez exactement « {expect} ».",
    srcAll: "Tout", srcTech: "TechTip", srcEgnyte: "Egnyte", srcParam: "Param",
    idxSkipFolder: "Dossier {s} introuvable, ignoré.",
    q: "Rechercher", phQ: "famille, modèle, dossier, client…", ftype: "Type de fichier",
    tAll: "Tous", tParam: "Paramètre/Firmware", tOffice: "Office",
    search: "Rechercher", clear: "Réinitialiser", results: "{n} résultats", resultsMax: "{n} résultats ({m} premiers affichés)", noRes: "Aucun résultat.",
    open: "Ouvrir", download: "Télécharger", copy: "Copier le chemin", sharepoint: "Ouvrir dans SharePoint", copied: "Copié !", needPc: "Ouvrir : cherchez ce chemin dans le dossier TechTip synchronisé.",
    notFound: "Fichier introuvable (index périmé ?).",
    tocHint: "trouvé dans le sommaire",
    techData: "Données technicien", techNone: "Pas de configuration TechTip", techClear: "Effacer",
    techName: "Nom", techMail: "E-mail", techPc: "PC", techPath: "Chemin", techKind: "Type", techDate: "Date de configuration",
    helpTxt: [
      "## Rechercher",
      "• Un seul champ. Chaque mot doit se trouver dans la famille, le modèle, le dossier, le client, le chemin ou la table des matières. Majuscules, espaces, tirets et underscores sont ignorés (ES 200 = ES200). Les familles et modèles de l'index s'affichent en tapant.",
      "• La table des matières d’un PDF compte aussi, pas le reste du texte. Ce résultat est classé plus bas et affiche « trouvé dans le sommaire ».",
      "• Un modèle avec des extensions par défaut (p. ex. Kerberos TPB-M04 → .kmc et .eep) les coche aussitôt. Aucune coche = tous les types. « Réinitialiser » vide le champ et décoche tout.",
      "• « Paramètre/Firmware » ou « Office » affiche seulement les cases de ce groupe (toutes cochées). Un second clic les replie. « Tous » réaffiche tous les types.",
      "• Le texte libre trouve aussi les traductions : « porte » trouve aussi « deur », « door », « Tür ». Majuscules et accents sans importance.",
      "• Résultats : les plus récents d'abord, pendant la saisie.",
      "## Index (PC)",
      "1. Synchronisez d'abord vous-même la bibliothèque SharePoint TechTip, y compris le dossier General. Sur chaque PC le dossier local s'appelle « TechTip - Documenten » (sous dormakaba Group) : le même nom, quelle que soit la langue de Windows.",
      "2. À l'ouverture, Looky lit looky-index.json dans le dossier choisi. Pour « TechTip - Documenten », c'est General\\Upload. Si vous choisissez General, Looky lit le dossier Upload. Si vous choisissez Upload, Looky lit le fichier directement là. Si le navigateur demande l'accès, touchez une fois « Accès requis » (ce bouton reste visible). Si la lecture échoue, l'index précédent reste. Les nombres, la date et les messages sur l'index, ainsi que « Mettre à jour l'index », n'apparaissent qu'avec « Gestion ». « Manuels Egnyte » reste toujours visible.",
      "3. Looky analyse ESC_Share et ESA_Share et écrit un seul index commun dans General\\Upload\\looky-index.json. Rien n'est écrit dans ESC_Share ni ESA_Share.",
      "• Les fichiers temporaires de synchronisation (.tmp, .tmp.drivedownload, .tmp.driveupload, ~$) et ceux qui disparaissent pendant la synchronisation sont ignorés. L'index est quand même écrit.",
      "4. Sur PC, vous pouvez ouvrir ou télécharger les résultats directement.",
      "• « Ouvrir dans SharePoint » (tous les appareils) ouvre le fichier dans le navigateur ; il faut internet et l'accès à TechTip.",
      "• Manuels Egnyte : choisissez une fois le dossier « AA- HANDLEIDINGEN - MANUELS ». Seuls les noms sont indexés (pas le contenu). « Ouvrir le dossier dans Egnyte » ouvre le dossier du fichier dans le navigateur (connexion requise). « Copier le chemin » met le chemin Z: exact dans le presse-papiers.",
      "• Egnyte AAS : choisissez une fois le dossier « AAS » (Z:\\Shared\\DEENN\\Tecdocu\\AAS). Même principe : noms seulement, « Ouvrir le dossier dans Egnyte » et « Copier le chemin ». Le lien web suit le même modèle et n'est pas encore vérifié.",
      "• Paramtool : « Mettre à jour l'index » inclut aussi General\\Upload\\projecten\\param (source Param). Si ce dossier manque, l'analyse continue.",
      "• Seul le PC d'index met l'index à jour automatiquement. Activez sous Gestion « Ce PC est le PC d'index » (éteint sur chaque appareil jusqu'à ce que vous l'activiez). « Mise à jour automatique » est activée. Looky compare alors toutes les 5 minutes, et quand la fenêtre redevient active, les dossiers déjà autorisés ESC_Share, ESA_Share, Param, Manuels Egnyte et Egnyte AAS : nombre de fichiers, noms, date de modification et taille. Aucune nouvelle demande d'accès. En cas de changement, la même mise à jour que « Mettre à jour l'index », et Gestion affiche « Modification trouvée, index mis à jour ». Les autres PC et les iPhones ne le font pas. « Mettre à jour l'index » sous Gestion reste possible.",
      "• Looky demande d'abord un code d'accès. « Verrouiller » dans la barre réaffiche cet écran. Cela empêche les autres personnes sur ce navigateur ; ce n'est pas une vraie sécurité.",
      "• Mettre à jour le sommaire : sur PC, lancer tools\\scan.ps1 (PowerShell). La première fois est lente ; ensuite seulement les PDF modifiés. Rechargez ensuite l’index.",
      "• Les données technicien en bas de cette aide viennent du script de configuration TechTip. « Effacer » ne les retire que de ce navigateur. Le chemin est le dossier TechTip attendu ; Looky n'en a pas besoin pour fonctionner.",
      "## iPhone / iPad",
      "1. Une fois : installez l'app Microsoft OneDrive et connectez-vous avec le compte dormakaba. Dans l'app Fichiers (Bestanden), activez OneDrive comme emplacement : Parcourir (Bladeren) > … > Modifier (Wijzig) > OneDrive aan.",
      "2. Touchez « 📂 Charger l'index » (Index laden).",
      "3. Choisissez OneDrive > TechTip (sous Partagé/Bibliothèques – Gedeeld/Bibliotheken) > General > Upload > looky-index.json. Pas dans ESC_Share ni ESA_Share.",
      "4. L'index reste sur l'appareil et la recherche fonctionne hors ligne. « Ouvrir dans SharePoint » (Openen in SharePoint) nécessite Internet.",
      "5. Rechargez l'index de temps en temps. Looky avertit lorsqu'il a plus de 30 jours.",
      "## Hors ligne",
      "• Ouvrez Looky une fois avec Internet (ou installez-la : icône d'installation Chrome / Safari → Partager → Sur l'écran d'accueil). Ensuite tout fonctionne hors ligne."
    ]
  }
};
