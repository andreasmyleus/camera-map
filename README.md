# camera-map

Karta över **publikt dokumenterade kameror på Åland**.

This repository maps **publicly documented cameras on Åland** — live webcams, official traffic cameras, crowd-mapped CCTV, and government cameras described in public sources.

![Karta över dokumenterade kameror på Åland](docs/aland-cameras-map.png)

## Vad som finns / What’s here

| Fil | Innehåll |
| --- | --- |
| `index.html` | Interaktiv karta (Leaflet) |
| `overview.html` | Översiktsvy för bild (hela Åland + Mariehamn) |
| `docs/aland-cameras-map.png` | Statisk karta |
| `data/aland-cameras.geojson` | Snapshot 2026-08-13 |

Öppna kartan med en lokal server, till exempel:

```bash
python3 -m http.server 8080
```

Sedan [http://localhost:8080](http://localhost:8080). `file://` fungerar inte eftersom kartan hämtar GeoJSON via `fetch`.

## Resultat 2026-08-13

**31 punkter** efter sökning i officiella API:er, operatörers webbplatser, nyheter, webcam-kataloger och OpenStreetMap.

### Publika bilder (10 platser)

Dessa har en stillbild eller liveström som vem som helst kan öppna:

| Namn | Kommun | Operatör | Länk |
| --- | --- | --- | --- |
| Fintraffic väderkamera Eckerö (Överby), 3 vinklar | Eckerö | Fintraffic | [Liikennetilanne](https://www.liikennetilanne.fi/sv/kelikamerat/Ahvenanmaa/Eckero/tie-99999/Aland_Eckero) |
| Högskolan på Åland, Västra hamnen | Mariehamn | Högskolan på Åland | [ha.ax](https://www.ha.ax/om-hogskolan/webbkamera/) |
| Mariehamns hamn | Mariehamn | Mariehamns Hamn Ab | [mariehamnshamn.ax](https://mariehamnshamn.ax/webbkamera/) |
| ÅSS Marina | Mariehamn | Åländska Segelsällskapet | [segel.ax](https://segel.ax/https-content-meteobridge-com-cam-390eafc609cd4cd8654570a6e4cbe73a-camplus-jpg/) |
| Kalders dammlucka | Jomala | Ålands Vatten | [vatten.ax](https://www.vatten.ax/vattentakter-och-vattenskydd/vattennivaer/webbkameror) |
| Dalkarby vattenverk | Jomala | Ålands Vatten | [vatten.ax](https://www.vatten.ax/vattentakter-och-vattenskydd/vattennivaer/webbkameror) |
| Lilla Båtskär, gruvtornet | Lemland | Ålcom / Leovind | [batskar.alcom.ax](https://batskar.alcom.ax/) |
| Enäs väderkamera | Kumlinge | Enäs | [home.aland.net/enas](http://home.aland.net/enas/vaderkamera.html) |
| Sottunga, Galejvikarna | Sottunga | Windy-bidragsgivare | [Windy](https://www.windy.com/webcams/1600236268) |
| Steel FM studiokameror (inomhus) | Jomala | Steel FM | [WorldCam](https://worldcam.eu/webcams/europe/finland/32000-aland-islands-jomala-steel-fm-radio) |

Fintraffic har **en enda** väderkamera på Åland i sitt öppna API (`C02590`). Den är den enda kameran i hela Digitraffic-setet (811 stationer) som ligger inom Ålands bounding box.

### Myndighetskameror utan publik bild (6 namngivna + fler ospecificerade)

Ålands landskapsregering använder väglagskameror för vinterväghållning. En offentlig rapport säger att det finns kameror på **femton ställen** (figur i rapporten, namnlistan är inte transkriberad). Nyhetskällor namnger:

- Eckerö Storby
- Prästö
- Långnäs
- Näfsby (Hammarland)

Målet i rapporteringen har varit upp till 20 kameror. Dessa har **ingen funnen publik liveström**.

Därutöver pågår sommaren 2026 en **ANPR-pilot** (automatisk nummerplåtsavläsning) vid färjfästena **Svinö** och **Degerby** på Föglölinjen. Offentligt dokumenterad, ingen publik video.

Källor: [Nya Åland](https://www.nyan.ax/nyheter/nya-vaglagskameror-ger-snabbare-plogning/), [halkbekämpningsrapport](https://www.regeringen.ax/sites/default/files/attachments/page/Halkbek%C3%A4mpning%20p%C3%A5%20%C3%85land%20-%20Rapport.pdf), [ANPR](https://www.regeringen.ax/infrastruktur-kommunikationer/anpr-automatisk-nummerplatsregistrering).

### OSM-övervakning i Mariehamn (15 noder)

OpenStreetMap hade 2026-08-13 **15** noder med `man_made=surveillance` på Åland, alla i Mariehamn (centrum, stadshus, Självstyrelsegården, Österleden, Baltic-arenan m.fl.). Inga hastighetskameror (`highway=speed_camera`) hittades i samma utsnitt.

Det är **crowd-mapping**, inte en officiell förteckning, och täcker inte skärgården.

## Vad det här inte är

- Inte alla kameror på Åland. Butiker, hamnskydd, privata fastigheter och de flesta kommunala/landskapskameror saknar publik lista.
- Inte en instruktion för att koppla upp sig mot stängda kameror.
- Inte exakta fästen för landskapets väglagskameror — de punkterna är by/hamn-nivå.

## Källor / Sources

1. [Fintraffic Digitraffic weathercam API](https://tie.digitraffic.fi/api/weathercam/v1/stations) — CC BY 4.0
2. [Liikennetilanne.fi Åland](https://www.liikennetilanne.fi/sv/kelikamerat/Ahvenanmaa)
3. [OpenStreetMap Overpass](https://overpass-api.de/) — ODbL
4. Operator pages linked above, plus [Ålcom Båtskär](https://batskar.alcom.ax/), [Enäs Kumlinge](http://home.aland.net/enas/vaderkamera.html), [Windy Sottunga](https://www.windy.com/webcams/1600236268)
5. Åland government public documents linked above
6. Webcam directories: WorldCam, SeeCam, meteoblue (Windy)
