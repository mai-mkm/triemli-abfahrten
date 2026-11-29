# Linienfarben: Rechercheprotokoll

## 2026-11-29
Tatsächlich ausgeführte Suchanfragen:
- Schweiz GTFS route_color Basel Bern Lausanne Lausanne TL TPG Linienfarben open data GTFS
- Zürich GTFS routes route_color opendata download VBZ

Ergebnisse:
- https://data.stadt-zuerich.ch/dataset/vbz_fahrplandaten_gtfs : ZVV-Tarifgebiet, wöchentliche Aktualisierung, routes.txt dokumentiert route_color und route_text_color; Archive 2026 und 2027 gelistet. ZIP noch nicht extrahiert.
- https://opentransportdata.swiss/en/cookbook/timetable-cookbook/gtfs/ : nationales Betreiberverzeichnis; agency_url kann ersatzweise auf SBB zeigen.
- https://opendata.swiss/dataset/dataset/fahrplan-2026-gtfs2020/resource/1beeeb00-217d-4542-a713-54a32f7bd652 : historischer nationaler Feed, kein aktueller Download nachgewiesen.
- Keine zusätzliche regionale Farbquelle durch diese zwei Suchanfragen bestätigt.

## Wiederholbares Verfahren (geplant)
1. Aktuellen nationalen Feed finden, agency.txt und routes.txt als Sollbestand erfassen.
2. Pro Betreiber offizielle Website, Open-Data-Portale, GTFS, Designmanual und Vektor-Liniennetzplan suchen. Suchbegriffe DE/FR/IT: Linienfarben, Liniennetzplan, couleur ligne, plan réseau, colori linee, mappa rete, route_color.
3. Suchanfrage, Datum, URL, Herausgeber, Version, Lizenz, Extraktionsmethode und Ergebnis speichern. Auch erfolglose Suchanfragen protokollieren.
4. Farben pro Quelle/Betreiber/Verkehrsmittel/route_id deduplizieren; separate Zuordnung zur nationalen ID verifizieren. Kartenfarben von Markenfarben unterscheiden. Fehlende Vordergrundfarbe als null speichern.
5. Abdeckung anhand des Sollbestands messen: verifiziert, offiziell keine Individualfarbe, ungeklärt. Keine Schätzung als offiziellen Wert speichern.
6. Wöchentlich Quellen erneut prüfen, Änderungen und Konflikte dokumentieren; bei Ausfall letzte gültige Daten behalten.
7. Vollständigkeit erst melden, wenn jede aktive Linie einem belegten Status zugeordnet ist. Keine automatische Veröffentlichung ohne Freigabe.

Status: Erstabgleich unvollständig; keine neuen Farbwerte in diesem Durchlauf. Quellenkatalog: line-color-sources.json.

## Weitere Recherche
Suchanfragen: `Schweiz GTFS route_color TPG Lausanne TL Basel BVB Bernmobil Linienfarben open data download`; `site:data.stadt-zuerich.ch vbz fahrplandaten gtfs zip 2026 routes`.
Nationaler Sollbestand, historischer Snapshot 2026-09-09, 235.9 MB: https://data.opentransportdata.swiss/dataset/3d2c18f9-9ef1-463f-a249-5c67604efd74/resource/fe5f2e22-156a-4375-9373-031ecdd7e72c/download/gtfs_fp2026_20260909.zip . Noch nicht heruntergeladen oder extrahiert; aktuellerer Snapshot erforderlich. ZVV-Katalog listet 2027-Archive. Keine neuen verifizierten Farbwerte.

## Weitere Suche 2026-11-29
Suchanfragen: `GTFS Switzerland regional route_color TPG TL Lugano Basel Bernmobil open data couleurs lignes GTFS`; `site:data.stadt-zuerich.ch vbz fahrplandaten gtfs download zip`.
TPG dokumentiert GetLinesColors (JSON/XML, lineCode und hexa, aktueller Betriebstag): https://www.tpg.ch/sites/default/files/2019-11/Opendata_tpg_documentation_utilisateurs_v12.pdf . Live-Zugriff nicht geprüft; Beispielwerte nicht übernehmen. geOps bietet nach Verkehrsmittel getrennte nationale Feeds: https://gtfs.geops.ch/ . Transitland nennt nationale Permalinks 2026 und 2027: https://www.transit.land/data/feeds/f-u0-switzerland . Keine neuen extrahierten Farben.

## Betreiber-Websuche 2026-11-29
Suchanfragen: `site:bvb.ch Liniennetzplan Basel Linienfarben tram PDF`; `site:bernmobil.ch Liniennetzplan Bern PDF Linien`; `site:t-l.ch plan réseau lignes couleurs Lausanne`; `site:vbl.ch Liniennetzplan Luzern PDF`.
- bvb-2026: https://www.bvb.ch/wp-content/bvb/dokumente/liniennetzplan/2026/Liniennetzplan_2026.pdf (official PDF); keine exakten HEX-Werte extrahiert.
- blt-network: https://www.blt.ch/mobilitaet/reisen/liniennetz-basel (official index); keine exakten HEX-Werte extrahiert.
- bernmobil-lines: https://www.bernmobil.ch/de/fahrplan-netz/fahrplan-nach-linien (official line index); keine exakten HEX-Werte extrahiert.
- vbl-2026: https://www.vbl.ch/fileadmin/01_vblAG/01_Fahrplaene_Netz/Fahrplaene_2026/Zonen_Netzplaene/Agglo_Luzern_A3_quer_25_web.pdf (official PDF); keine exakten HEX-Werte extrahiert.
- postauto-network: https://www.postauto.ch/de/fahrplan-und-netz/liniennetz (official regional PDF index); keine exakten HEX-Werte extrahiert.
- basel-history: https://www.wp.tram-bus-basel.ch/2020/04/18/linienfuehrung-und-nummerierung/ (secondary descriptive colors); keine exakten HEX-Werte extrahiert.
Lausanne: Suchresultat von 2022 nicht als aktueller Farbnachweis geeignet. Basel: sekundäre Quelle nennt Farbgruppen und Schriftfarben, keine exakten HEX-Werte. Keine neuen verifizierten Farbwerte.

## Betreiberrecherche: Lugano, Neuchâtel, Lausanne
Tatsächliche Suchanfragen: `site:t-l.ch plan réseau lignes Lausanne pdf`, `site:tplsa.ch mappa rete linee Lugano pdf`, `site:transn.ch plan réseau lignes pdf`.
- tpl-lines: https://www.tplsa.ch/3/0/newlinee-e-orari-cerca.html (official line index)
- tpl-line8: https://www.tplsa.ch/15/28/new2r-linee-orari-linea-8.html (official individual line)
- transn-plans: https://www.transn.ch/plans/ (official plan index)
- transn-2026: https://www.transn.ch/fileadmin/transn/pdf/Plans/plan_reseau_2026_transN.pdf (official PDF valid 2025-12-14 to 2026-12-12)
- tl-historical: https://www.t-l.ch/app/uploads/2024/12/N%C2%B05_En-ligne-directe-avec-les-communes_avril-2024.pdf (historical PDF)
Wiederverwendbare Regel: Bei fehlender Linienfarbe zuerst Betreiber-Website und einzelne Linienseiten prüfen, dann aktuelle Netzpläne und deren Vektorfarben, anschließend offizielle Geodaten. Alte Pläne nur als historische Hinweise speichern; Kartenfarben nicht automatisch als Markenfarben behandeln. Quellenverzeichnis vor jeder Suche lesen und offene Betreiber priorisieren. Keine neuen exakten Farben extrahiert.

## Zug und St. Gallen
Suchanfragen: `site:stadtbus.ch Winterthur Liniennetzplan 2026 Linienfarben`; `site:vbsg.ch Liniennetzplan St Gallen 2026`; `site:zvb.ch Liniennetzplan Zug 2026`.
- vbsg-network: https://www.vbsg.ch/home/fahrplaene-netzplan/linien-und-zonenplan.html
- vbsg-lines: https://www.vbsg.ch/home/fahrplaene-netzplan/fahrplan-nach-linien.html
- zvb-2026: https://www.zvb.ch/fileadmin/Files/Fahrplan/ZVB/2026/Liniennetzplan.pdf
- zvb-2027: https://www.zvb.ch/fileadmin/Files/ZVB/Bilder_nach_Seitenstruktur/Fahrplan_und_Tickets/ZVB_Liniennetzplan_2027.pdf
- zvb-lines: https://www.zvb.ch/fahrplan/fahrplan-zvb-2026/
ZVB 2026 gültig bis 12.12.2026, 2027 ab 13.12.2026. VBSG: Netzplan und Linienverzeichnis. Winterthur: kein verwertbarer Treffer in dieser Suche. Exakte Farbwerte nicht extrahiert; keine neuen Farbsätze.

## Verifizierte Webrecherche und Downloadversuch
Suchanfragen: `site:data.stadt-zuerich.ch vbz fahrplandaten gtfs routes route_color download 2026`; `Schweiz Liniennetzplan Linienfarben Stadtbus Winterthur Aarau Chur Fribourg Sion 2026 PDF`.
- https://churbus.ch/linienplan und https://churbus.ch/downloads : aktueller TransReno-Zonenplan 2025/26 gelistet.
- https://churbus.ch/wp-content/uploads/2020/12/t65143-transreno-gultig-ab-01062023.pdf : historischer Plan; Downloadversuch scheiterte an DNS im Arbeitscontainer; keine RGB-Extraktion.
- https://www.gr.ch/DE/institutionen/verwaltung/dvs/are/themen/2_Massnahmendokumentation.pdf : Planungsdokument 2025, nicht als aktueller Betriebsfarbnachweis verwenden.
- https://www.sbb.ch/de/reiseinformationen/bahnverkehrsinfo/streckennetz-netzplaene.html : offizielles Kartenverzeichnis.
- https://www.postauto.ch/de/fahrplan-und-netz/liniennetz : regionale Netzpläne auch für A-Welle, Wallis und Zentralschweiz.
- ZVV GTFS 2026/2027 und route_color/route_text_color erneut bestätigt. Keine neuen exakten Farben.
