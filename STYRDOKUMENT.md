# STYRDOKUMENT – Simplify för Bforartists 3.5.1
**Version:** 1.0 (styrande produkt- och teknikdokument)  
**Datum:** 2026-12-09  
**Repository:** https://github.com/Northsw-spec/Simplify  
**Masterprompt:** [MASTERPROMPT.md](MASTERPROMPT.md)  
**Gäller för:** hela produktlivscykeln från arkitektur och prototyp till release, export och underhåll.

> **Produktmål:** Simplify ska vara en komplett, pålitlig och effektiv impostor-generator i **Bforartists 3.5.1**. Den ska automatiskt konvertera komplexa modeller till förenklad geometri och en shader som återskapar deras utseende från skiftande perspektiv, med atlasdelning, korrekt objekthantering, hög materialfidelitet, inställbart djup och omfattande verifiering.

**Viktigt:** Detta är en kravspecifikation, inte en beskrivning av färdig kod. En grön CI-körning bevisar inte att en visuell Blender-shader fungerar. Ord som "exakt", "identisk", "en draw call" och "snabbare" kräver mätdata.

---

## 1. Omfattning, källor och evidens

### 1.1 Underlag
A. Användarens video **Thomas R. Murphy – Imposter Syndrome, BCON26**: https://www.youtube.com/watch?v=qBPuZ-1StZc samt transkription som delades i utvecklingskonversationen.  
B. Den officiella funktionsbeskrivningen och dokumentationen till *Imposter Cards: Nacho Time* (använd som specifikationsförebild, inte som okontrollerat kodbibliotek).  
C. Bforartists 3.5.1: https://www.bforartists.de/bforartists-3-version-3-5-1/  
D. Blender 3.5 API: https://docs.blender.org/api/3.5/  
E. Repoets egna fixtures, reproducerbara tester, användargodkända jämförelser och verifierade källkodsändringar.

Föredraget bekräftar sex ortografiska vyer, virtuella projektionsplan med koordinat-swirling/swizzling, inkommande strålvektor, längd/jämförelser, sampleoptimering före atlasuppslag, raycast-djup, depth editor, single/tri-planar, atlaspackning, PBR-relaterade uppgraderingar, LOD, join och visad motor-export. Presentationen **bevisar inte** fullständig shadernodgraf, alla packningsalgoritmer, proprietär kodidentitet eller generaliserbar benchmarking.

Observerade delar ska citeras med tidsstämpel där möjligt (exempel: ungefär **05:15** projektionsmatematik, **05:40** kamerarelaterat displacement, **06:00–07:30** virtuella plan och sexvyer, **09:39** depth editor). Exakta tidsangivelser är indexhjälp, inte kodspecifikation. Korrigera om de inte stämmer i aktuell videofil.

### 1.2 Definition av likhet
- **Funktionsparitet:** motsvarande användarsynligt arbetsflöde och jämförbar funktionalitet i klart deklarerade lägen.
- **Visuell paritet:** kontrollerade A/B-renderingar ger fördefinierat godkänd avvikelse inom specificerat avstånd, material och synvinkel.
- **Teknisk identitet:** samma interna algoritm, noder och datastruktur är **inte påvisad** och får inte påstås på grund av videolika resultat.
- **Prestandaparitet:** uppmätt under samma hårdvara, scen, upplösning, ljus, antal objekt och renderinställningar.
- Använd inte "exakt identisk" som releaseetikett utan tillräcklig objektiv evidens. En oberoende implementation är tillåten; likhet måste förtjänas med tester.

### 1.3 Rättigheter och tillgångar
- Återskapa metoder självständigt. Återanvändning av eventuell GPL-källkod kräver att rättighets- och licensvillkor för **den aktuella versionen** verifieras och följs, inklusive attribution och distributionskrav.
- Lägg inte användarens MP4, föredragsskärmbilder, tredje parts projektfiler eller proprietära texturer i det publika repot utan uttryckligt tillstånd och verifierad licens.
- Testassets ska vara egenproducerade eller komma med tydlig, kompatibel licens (t.ex. relevanta CC0-tillgångar).
- Projektlicens ska definieras konsekvent för källkod och distributionspaket; GPL-3.0-or-later är avsedd policy tills licensfil har granskats och fastställts.

---

## 2. Plattform och hårda tekniska ramar

| Egenskap | Bindande krav |
|---|---|
| Produktnamn | Simplify |
| Primär värd | **Bforartists 3.5.1** |
| Python-API | Blender **3.5.1 `bpy`**, verifierad med faktisk målinstallation |
| Add-on-format | Traditionellt paket med `bl_info`, `register`, `unregister`, installerbar ZIP |
| Renderbakning | Eevee **`BLENDER_EEVEE`** i 3.5; Cycles om separat verifierat |
| Material | Blender 3.5 shader nodes, självständig funktion i sparad .blend-fil |
| UI | Bforartists 3.5.1 3D View/Sidebar och korrekta operators/panels |
| Primär distributionsform | Installations-ZIP + källkod + dokumenterade tester |
| Referensplattformar | Linux prioriteras; Windows/macOS testas före generellt stödanspråk |
| Icke-kompatibelt | Automatisk användning av Blender 4.x/5.x API, `BLENDER_EEVEE_NEXT` utan versionsrätt motivering, otestade nya nodesockets |

Skapa en **API-kompatibilitetsmatris** med exakt klass, property, socket, introducerad version, faktisk testversion och eventuell fallback. Om Bforartists modifierar UI eller menyvägar ska installation och instruktioner kontrolleras i Bforartists, inte härledas enbart från Blender-skärmbilder.

---

## 3. Användarflöden

**UF-01 Installera:** användare installerar en ZIP via Bforartists Preferences → Add-ons och kan aktivera/avaktivera och avinstallera utan att korrupta blendfiler uppstår.  
**UF-02 Generera:** användaren markerar ett eller många mesh-objekt, väljer läge/kvalitet, får progress och korrekt genererade impostors utan att källmeshar förstörs.  
**UF-03 Förhandsgranska:** jämför original och impostor från flera kameravinklar, ser avståndströskel, geometri och aktuell atlas.  
**UF-04 Redigera:** justera sidspecifikt djup, förskjutning, skala, alpha och slicing; resultat uppdateras utan ombakning om inte källdata behöver ändras.  
**UF-05 Uppdatera:** förändring i originalmesh/material kan bakas om deterministiskt och uppdatera enstaka objekt utan att slå sönder andras atlasreferenser.  
**UF-06 LOD:** aktivera in- och urväxling av mesh med stabilt beteende i viewport, rendering och animation.  
**UF-07 Join/Batch:** kombinera kompatibla impostor-objekt på ett sätt som förbättrar faktisk renderingsprestanda.  
**UF-08 Spara/öppna:** all data som behövs för rendering finns kvar efter omstart och även utan installerad Simplify.  
**UF-09 Exportera:** få användbara assets/materialer och reproducerbar motsvarande shader i vald verifierad målmotor.  
**UF-10 Återställ:** helt säkert återgå till originalobjekt och ursprunglig synlighet, utan överblivna temporära objekt.

### 3.1 UI-minimikrav
Sidor/sektioner: **Generate**, **Quality/Textures**, **Geometry/Shader**, **Depth Editor**, **Atlas**, **LOD**, **Join/Optimize**, **Export**, **Diagnostics**. Visa endast funktioner som existerar; framtida kontroller ska inte antyda att knapparna fungerar. Förhandsvisning av minnesbehov/tid får anges som *uppskattning*, aldrig som uppmätta värden.

Säkra arbetsflöden omfattar markering, uppdatering, ångra/gör om där Blender stöder det, tydliga fel vid ogiltiga objekt och framgångsmeddelande först när bilddata/material faktiskt är genererat.

---

## 4. Full funktionsmatris och verifieringskrav

| ID | Prioritet | Funktion / definition av färdigt | Verifiering |
|---|---|---|---|
| F-001 | P0 | Installera/aktivera/avregistrera add-on utan dubbelregistrering eller kvarvarande handlers | T1 |
| F-002 | P0 | Analysera markering, evaluated mesh/modifiers, transform och bounds utan att ändra källmodell | T1, T3 |
| F-003 | P0 | Sex separata ortografiska renderingar (+X/−X/+Y/−Y/+Z/−Z) i dokumenterad ordning, korrekt orientering | T1, T2 |
| F-004 | P0 | Fungerar för källmodell **utan original-UV**, från dess faktiska renderade utseende | T1, T2 |
| F-005 | P0 | Single-Plane med kameraberoende *volumetrisk/perspektivkorrigerad* synillusion, inte endast kameravänt foto | T2 |
| F-006 | P0 | Välj/sortera relevanta virtuella plan och eliminera uppenbart felaktig bak-/framsidesprojektion | T0, T2 |
| F-007 | P0 | UV-atlas för minst flera valda objekt; metadata/ID stöder packning, sampling och sparning | T0, T1 |
| F-008 | P0 | Bevara original, material, visibilitet och scens renderkonfiguration; säkert restore efter fel | T1, T3 |
| F-009 | P0 | Korrekt hantering av icke-uniform skala, rotation, negativ skala och numeriska gränsvärden | T0, T2, T3 |
| F-010 | P0 | Färdiga impostor-meshar och shader fungerar efter save/reopen utan aktiv add-on | T1 |
| F-011 | P1 | Tri-Planar med **tre fysiska plan** och validerad förbättring av skuggor/reflektioner där tillämpligt | T2 |
| F-012 | P1 | Six-Plane med **sex fysiska plan**, korrekt ordning/dubbelsidor och dokumenterad visningsfördel | T2 |
| F-013 | P1 | Bakning/kanalpackning för albedo, alpha, normal, roughness, metallic, AO och emission | T1, T2 |
| F-014 | P1 | Shaderinställningar Low/Medium/High med dokumenterade samples, kvalitet och gränser | T2, T4 |
| F-015 | P1 | Djupestimering genom flera raycasts per sida; hanterar hål/konkavitet/öppen mesh | T0, T2 |
| F-016 | P1 | Depth Editor för sex sidor och explicit offset/djup; ändringar överlever återöppning | T1, T2 |
| F-017 | P1 | Multi-Slice/parallax med repeterbar occlusion och fallback där djup inte går att bedöma | T2, T3 |
| F-018 | P1 | Transparency, alpha clip, materialbelysning och normalsvar i målversionens Eevee | T2 |
| F-019 | P2 | Adaptiv atlaspackning och mip/edge padding utan texturläckage, robust vid flera atlas-sidor | T0, T2, T4 |
| F-020 | P2 | Valbar texturupplösning, antal tiles/pixlar, kanalprofil och minnesbudget | T0, T1, T3 |
| F-021 | P2 | Automatisk LOD original↔impostor, när/fjärrgräns, render- och animationsstabilitet | T1, T2 |
| F-022 | P2 | Join Impostors för kompatibla batcher med bibehållet atlasindex och minskat objektarbete | T1, T4 |
| F-023 | P2 | Om-bake av enstaka objekt, stabila käll-ID:n, uppdatering av delade atlaser | T1, T3 |
| F-024 | P2 | Progress/cancel/felåterhämtning för bakning utan läckande scener, bilder eller dolda källor | T1, T3 |
| F-025 | P2 | Diagnostik: atlasutnyttjande, antal polygoner/draw calls där mätbart, VRAM, kvalitet/profil | T4 |
| F-026 | P3 | Godot-export: filer, metadata, fungerande motoranpassad shader; kalibrerad jämförelse | T4 |
| F-027 | P3 | Unity-export: material/texture binder och fungerande motoranpassad shader | T4 |
| F-028 | P3 | UPBGE-export/kompatibilitet i verifierad version där det kan stödjas | T4 |
| F-029 | P3 | Installation, exempelprojekt, testade presets, manual, ändringslogg, release-ZIP | T1–T4 |
| F-030 | P3 | Kvantifierad visuell likhet och prestandajämförelse mot referens, utan ogrundade löften | T2, T4, T5 |

**Kravstatus** dokumenteras som `NOT STARTED`, `IN PROGRESS`, `IMPLEMENTED UNVERIFIED`, `FAILED`, `VERIFIED` eller `ACCEPTED EXCEPTION`. "Implemented" är inte samma sak som "verified". Godkända undantag kräver skriftlig användaracceptans och beskrivna konsekvenser.

---

## 5. Datastruktur, konventioner och pipeline

### 5.1 Pipeline
`Scene/Selection → Source Snapshot → Evaluated Geometry/Material Inspection → Bounds/Raycast → Six Ortho Capture Views → Semantic Render Passes → Per-View Tiles → Adaptive Atlas → Versioned UV & Metadata → Shader/Geometry → Preview/Editor → LOD/Batch → Save/Export`.

Alla steg ska ha:
- explicit input, output, felmodell och ägare av temporära resurser;
- testbar determinism där möjligt;
- validering av format, storlek och kompatibilitet;
- transaktionsliknande commit/rollback så att en halvfärdig bake inte förstör scenen;
- möjlighet att felsöka genom versionssatt metadata i .blend utan att bero på objektnamn.

### 5.2 Domänobjekt och datafält
Rekommenderad logisk representation (kan bytas om verifierat bättre):
- `SourceRecord`: permanent UUID, objektreferens, mesh/material-hash, evaluated bounds, transform, ursprunglig synlighet, collections, modifierare.
- `CaptureSettings`: render engine, renderpassprofil, upplösning, samples, färghantering, 6-face-konvention, alfa, pad.
- `FaceCapture`: face enum, camera basis, ortografisk utbredning, depth range, renderpass och pixelorigin.
- `AtlasPage`: schema version, dimension, padding, pass/channel, pixel format, tiles, color space.
- `AtlasEntry`: source UUID, sida, pixelrektangel, UV-transform, orientering, depth bounds och kvalitetsprofil.
- `ImpostorRecord`: source UUID, läge, geometrireferenser, shadergrupp, atlasversion, renderprofil, LOD-inställningar.
- `BakeJob`: unikt jobb-ID, status, progress, tempregister, felkod, commit/rollback.

Lagra metadata antingen som versionssatta Custom Properties, datablock/PropertyGroups eller externa manifest med inbäddade referenser. Migrering och schemaändringar ska testas. Undvik att behandla objektnamn som unika, beständiga nycklar.

### 5.3 Koordinatstandard
- **Local**: originalobjektets egen axelbas och dimensionsdata.
- **World**: positioner efter `matrix_world`.
- **Camera/view**: kameraposition, riktning, incoming ray och handedness.
- Face-ordning: `+X, -X, +Y, -Y, +Z, -Z` (ändra inte ordning utan schema- och migrationstest).
- Deklarera om normaler lagras i objekt-, världs- eller tangentrum och transformera dem korrekt vid negativa/icke-uniforma skalor.
- Alla UV-konventioner (upp/ned, alpha, sample-center, padding) måste vara explicit definierade och testade med sex asymmetriska färgmönster.
- Kameraväxling ska inte orsaka nyckfull orientering eller att kartans baksida visas.
- Hantera när kamera ligger inne i bounds, på ytan, längs axeln eller exakt vid singularitet; undvik division med noll och NaN.

### 5.4 Captures och material
- Rendera varje av de sex sidorna som ett **ortografiskt** sampel av det **utvärderade** objektet. Bounds bör beräknas efter modifiers/geometrinoder när möjligt; för oläsbara instanser ska det finnas explicit fallback.
- För ren PBR måste **albedo** skiljas från redan belyst beauty pass; färg/ljus får inte dubbelappliceras.
- Normalriktning och normaltransform dokumenteras, roughness/metallic/AO är linjära data, emissive är eget ljusbidrag, alpha/occlusion har egen representation.
- Färgrymder och bitdjup ska deklareras per pass, och packad kanaldata ska inte tyst behandlas som sRGB.
- Materialnoder som inte kan bakas exakt ska ge tydlig begränsning/fallback. Använd inte 'resultat ser rimligt ut' som enda kvalitetstest.
- Använd högst det av layouten tillåtna antal atlaser och validera dimensioner innan minne allokeras; respektera hårdvarubegränsningar.

---

## 6. Shader- och geometrikrav

### 6.1 Grundprincip: single-plane-volym
Single Plane ska använda en *enda faktisk mesh-yta* och rekonstruera de virtuella bildplanens synliga sidor med object-/view-/incoming-koordinater. Den måste vara mer än vanlig camera-facing billboard/flipbook. Principen från föredraget:
1. Transformera inkommande synstråle till definierat koordinatrum.
2. Härled projektion/skärning för möjliga ±X/±Y/±Z-sidor; axelomkastning där den är korrekt och billigare än allmän rotation.
3. Beakta vilka högst tre potentiellt synliga ortogonala sidor som kan bidra för en kamerariktning.
4. Sortera med deterministiskt djup/avstånd och förena UV-/sidesval **före** relevant atlasuppslag när möjligt.
5. Sampla giltiga kanaler, beräkna alpha, normal och materiell respons, och hantera perspektiv och depth clipping.
6. Kompensera skala i nodeberäkningen – även icke-uniform/negativ skala – och prova kamerarörelse utan texturflimmer eller steg.
7. Definiera robust fallback när stråle och virtuellt plan är nästan parallella.

En användbar matematisk härledning för ray/plane är `t = dot(Q-P, n) / dot(V, n)`, `H = P + t V`; detta är **en härledning att verifiera**, inte bevis för originalkodens exakta ekvationer. Ha oberoende Python-referenstest för samma skärnings-/sorteringslogik som shadern. Verifiera med isolerade normal-/UV-/depth-visualiseringsmaterial.

### 6.2 Kvalitetslägen
- **Low**: tydlig lägsta kostnad och deklarerade egenskaper.
- **Medium**: normal/PBR-tillägg enligt testad implementering.
- **High**: ytterligare PBR/depth/occlusion där det är visuellt motiverat.
- Ange verkliga texturhämtningar per kanal/profil, inte ett universellt löfte om 'en sampling totalt'. En gemensam shader/atlas betyder heller inte automatiskt 'ett draw call'.

### 6.3 Tri-Planar och Six-Plane
- **Tri-Planar** har tre faktiska plan, lämpliga för bättre skuggkastning/reflektionsrespons. Skillnaden mot de tre *virtuella* shaderplanen ska framgå av kod, UI och tester.
- **Six-Plane** har sex faktiska sidor och ska verifieras vad gäller orientering, UV, backface, shadow och normal.
- Vissa skuggeffekter kan vara approximativa; markera vilka renderlägen som har bekräftad funktion.
- Bygg inte onödig geometri i Single-Plane-läget för att dölja ett olöst shaderfel.

### 6.4 Depth Editor och multi-slice
- Initiera djup från raycasting mot utvärderad mesh i flera riktningar. Hantera hål, öppna ytor och extrema bounds.
- Minsta redigerbara sidor: +X, −X, +Y, −Y, +Z, −Z; visa säker skala/enhet och återställningsmöjlighet.
- Multi-slice får inte anta att ett enda djupvärde kan representera flera skikt. Beskriv kanalval, sorteringsordning, alpha och kostnad.
- En ändring i depth editor ska påverka shader/material och inte tyst ändra originalgeometri.

---

## 7. Atlas, flera objekt, LOD och join

### 7.1 Atlaspackning
- Många källobjekt ska kunna dela atlaser och ett material för motsvarande pass, med korrekt rektangelpackning utifrån proportioner.
- Det ska finnas texel-/mipmap-padding, korrekt filtrering och hantering av alpha-marginaler; inga spöksidor eller färgläckor över tile-gränser.
- Om en atlas inte räcker ska logisk paginering vara kontrollerad; minimera draw calls men offra inte korrekthet eller VRAM-säkerhet.
- Bevara atlasmetadata/version när en mesh ändras och vid ombakning; fel omfördelning får inte rikta andra objekt mot fel tile.

### 7.2 LOD
- LOD ska kunna växla mellan original och impostor baserat på dokumenterat avstånd eller bildskärmsprojektion, med hysteres för att minska flimmer.
- Aktiv kamera, renderkamera, viewport och animation ska ge förutsägbart beteende.
- Källmodellen ska finnas kvar. Restore tar bort endast av Simplify ägda temporära/deriverade resurser.
- LOD får inte kräva kostsamma full-scensökningar på varje frame om det finns effektivare verifierbara lösningar.

### 7.3 Join och instanser
- Join endast om shader, atlaslayout, målmaterial, version och transformdata är kompatibla.
- Testa många objekt; mät CPU-, GPU- och draw-call-förändring separat.
- 100-tusentals objekt är ett benchmarkscenario, inte ett obligatoriskt löfte om obegränsat stöd på varje dator.
- Bevara källkoppling, per-objekt UV/atlasindex och möjligheten att återställa även efter join.

---

## 8. Målmotorer och export

| Motor | Mål | Godkänt när |
|---|---|---|
| Bforartists 3.5.1 | Primär redigering och rendering | Alla obligatoriska funktioner fungerar i versionsriktig installation |
| Blender 3.5.1 | Kompatibilitets- och felsökningsreferens | Tester visar likvärdigt `bpy`-beteende för påstådda funktioner |
| Godot | P3-export | Import, material och projektion fungerar i fastställd Godot-version |
| Unity | P3-export | Import samt material-/texturbindning via verifierad editor-/runtimekod fungerar |
| UPBGE | P3-kompatibilitet | Dokumenterad kompatibilitet med vald version, eller tydligt begränsat stöd |
| Unreal | **Inte obligatoriskt** | Thomas anger själv att han inte prioriterade detta; inget implicit exportlöfte |

En exporterad mesh/glTF med vanliga material är **inte likvärdig** med överförd procedural impostor-shader. Export kräver ett eget korrekt motsvarande shadersystem och reproducerbara mottagartester. Motorversioner ska låsas när arbetet startar, inte gissas i förväg.

---

## 9. Kvalitetsplan: tester och scenbibliotek

### 9.1 Testnivåer
- **T0 Python:** ren matematik, UV/atlas, sexsidig orientering, datakontrakt, migrering, minnesgränser, felparametrar.
- **T1 Bforartists integration:** kör i **Bforartists 3.5.1**, installera, aktivera, generera, omgenerera, avbryt, restore, spara/öppna, avaktivera; kontrollera state före/efter.
- **T2 Visuell golden-scen:** rendera original och proxy med samma kameror/ljus och fast sample-inställning; kontrollera på flera avstånd och vinklar; separata tester för color/alpha/depth/normal.
- **T3 Robusthet:** frys och undantag, otillåtet objekt, modifierare, instanser, negativa/icke-uniforma skalor, tomt mesh, UV-lös källmodell, extremt tunn geometri, flera material, transparent objekt, concavity och datarensning.
- **T4 Prestanda/export:** reproducera scen, hårdvara/CPU/GPU/drivrutin, upplösning, Eevee/Cycles, antal unika assets, antal instanser, atlasstorlek, render-/frame-tid, draw calls och VRAM; mät flera gånger.
- **T5 Referensjämförelse:** A/B mot lagligt förvärvad originaladd-on och referensassets när tillgängliga; isolera skillnader i shader, UV, shading och rendering.

### 9.2 Minsta golden fixtures
1. Asymmetriskt märkt kub: sex distinkta ansikten och exakta UV-riktningar.
2. Sammansatt objekt utan UV, med olika material.
3. Träd/buske med alpha-testade blad och hård stam.
4. Kassettdäck/radio med skärm, metall och rundade detaljer.
5. Konkav maskin/handkärra med hål och genomgående öppningar.
6. Tunn panel, långa smala rör och extrema proportioner.
7. Objekt med negativa och icke-uniforma skalningar, rotationer och modifierare.
8. Samling med många olika geometrier/småobjekt, multipla atlaser och join.
9. Transparent/emissive objekt, material med AO och normaler.
10. LOD-animation med flyttad kamera och save/reopen.

Generera och spara testbilder med versionssatt naming, scenkonfiguration och SHA på källasset. Testerna ska vara körbara utan extern nätverksåtkomst.

### 9.3 Godkännandemått
- **Korrekthet:** inget UV-spegelbyte, okontrollerad avklippning, fel face-ordning, felaktigt ursprungsobjekt eller trasig rollback i definierade scener.
- **Visuell kvalitet:** mät silhouette IoU, färgdifferens (vald metrisk definition), normal-/ljusavvikelse och temporal stabilitet. Definiera **per-fixture och per-avstånd** godkända toleranser efter baseline; hitta inte på en universell pixelsiffra före kalibrering.
- **Prestanda:** rapportera råa tider, spridning, bildkvalitet och minne. En förbättring är inte godkänd om renderingen blivit oanvändbar eller skapat större oacceptabla artefakter.
- **Tillförlitlighet:** generera→undo/restore→generera upprepade gånger och visa att scen, atlas och objektdata inte växer okontrollerat eller blir korrupta.
- **Persistence:** både atlas-bildbytes och noder överlever en riktig save/reopen och fungerar efter att add-onen avinstallerats.

### 9.4 CI-policy
GitHub Actions ska normalt köra snabba T0-kontroller, ZIP-byggande, schema-validering och måttliga statiska kontroller. T1–T5 körs på verifierade målmiljöer och relevanta milstolpar. Status ska exponera **NOT RUN** tydligt när 3.5.1 runtime saknas. Ingen grön PR enbart på grund av trivial syntaxkontroll om kravet rör renderad shader.

---

## 10. Projektstruktur och kodkontrakt

Rekommenderad struktur (utvecklaren får förändra efter motiverad granskning):

```text
Simplify/
  MASTERPROMPT.md
  STYRDOKUMENT.md
  AGENTS.md
  README.md
  LICENSE
  simplify/
    __init__.py
    properties.py
    ui/
    operators/
    domain/
    math/
    capture/
    passes/
    atlas/
    shader/
    geometry/
    depth/
    lod/
    export/
    jobs/
    diagnostics/
  tests/
    unit/
    integration_bfa351/
    golden/
    stress/
    benchmark/
  scripts/
    package.py
    verify_environment.py
  docs/
    DESIGN_DECISIONS.md
    FORMAT.md
    TEST_MATRIX.md
    USER_GUIDE.md
    CHANGELOG.md
  .github/workflows/
```

Allt behöver **inte** byggas om på en gång. Nuvarande v0.1.0-prototyp i PR #1 har plattare modulstruktur; migrera gradvis efter testning. Arkitekturmoduler får inte skapa cirkulära `bpy`-beroenden. Data-/shaderformat ska dokumenteras. Jobb ska vara idempotenta där det är möjligt; samtidiga körningar får inte skriva samma atlas utan låsning eller kontroll.

---

## 11. Säkerhet, dataskydd och krasstålighet
- Källa förstörs inte: skapa nya datablock, dölj och spara exakt ursprungligt tillstånd; om användaren tar bort källan manuellt rapporteras det.
- Ingen tyst radering av främmande collection, object, image, material eller renderfil.
- Alla temporära filer ligger under en unik kontrollerad arbetskatalog och rensas; extern användarfil skrivs inte över utan explicit val.
- På fel/abort: återställ scenens kamera/renderinställningar, visibilitet, active object, selection och ägda resurser där det går; rapportera kvarvarande artefakter om rollback misslyckas.
- Paketerade atlasbilder ska kontrolleras innan originalresurser göms. `save` får inte vara beroende av `/tmp` eller maskinspecifika sökvägar.
- Kör inte okänd tredjepartskod, dynamiska nätverksskript eller byggprocesser med obefogad behörighet; undvik dependency-installation utan granskning.
- Testa begränsningar innan atlas-allokering: maxdimension, tile count, bytes och produkten av upplösning × kanalpass × objekt.
- Felmeddelanden måste vara handlingsbara; inte exponera interna personliga filvägar i publicerad telemetri/loggar.

---

## 12. Milstolpar och leverabler

| Milstolpe | Leverabel | Grind till nästa |
|---|---|---|
| **M0 – Baslinje** | Reproducera PR #1 och validera grundläggande capture, atlas, pack och rollback i målapp | T1 PASS eller buggar dokumenterade och åtgärdade |
| **M1 – Kärnshader** | Äkta single-plane perspektivprojektion, stabilt face-urval, testbar matematik | T0/T2 PASS för orientering/strålskärning |
| **M2 – Djup/PBR** | Fullt kanalpackad materialbakning, normal/roughness/metal/AO/emission, Depth Editor, multi-slice | T1/T2 PASS på golden fixtures |
| **M3 – Geometrilägen** | Single/Tri/Six med lämpliga skuggor/reflektioner och dokumenterade avvikelser | T2 PASS per läge |
| **M4 – Produktivitet** | Adaptive atlas, många objekt, ombakning, join och kamera-LOD | T1/T3/T4 PASS |
| **M5 – Motorer** | Godot, Unity, ev. UPBGE med testad shader/materialparitet | T4 PASS per påstådd motor |
| **M6 – Release** | ZIP, användarmanual, example .blend, change log, prestandarapport, verifieringsprotokoll | Alla obligatoriska F-ID VERIFIED eller användargodkänt undantag |

Varje milstolpe avslutas med redovisad commit, miljö, testmatris, kvarvarande fel, regressioner och kort demonstrationsunderlag. Inget milestone räknas färdigt enbart av merged PR.

---

## 13. Riskregister

| Risk | Allvar | Motåtgärd |
|---|---|---|
| Shadern blir en vanlig billboard med övertygande demo men fel perspektiv | Kritisk | M1 fokuserar på faktiskt ray/plane-urval och orbiterande kamera |
| Shadern fungerar i Blender 4 men inte Bforartists 3.5.1 | Kritisk | Versionslåst testmiljö/API-referens |
| Falsk PBR genom bakad beauty-image och dubbelljus | Hög | Separata albedo/normal/roughness/metallic-pass |
| Atlas bleeding, spegelvända UV, fel källa efter repack | Hög | Sex asymmetriska fixtures, schema-ID, paddingtester |
| Splittring av source/proxy eller förlorade filer vid cancel | Kritisk | Transaction/rollback, UUID och save/reopen-test |
| Felaktiga draw-call-löften eller hög GPU-kostnad i avancerad shader | Hög | Profilering per shaderkvalitet, meshkostnad och atlas |
| Out-of-memory på hundratals stora objekt | Hög | Budget, paginering, preview/checks före allocation |
| Export ger mesh men ingen körbar shader | Hög | Runtime-test i mottagarmotorn |
| CI visar PASS utan riktig Bforartists-rendering | Kritisk | Obligatorisk T1/T2-skillnad i status |
| Projektet stannar i många små triviala PR:er | Medel | Milstolpefokus, aktiv PR, samlad granskning |

---

## 14. Beslut, ändringsstyrning och GitHub
1. **main** är styrande för detta dokument och Masterprompten. För ändringar i dessa ska motivering och konsekvens beskrivas; betydande produktomfång ändras inte utan användarbeslut.
2. Vid skrivandet finns en **draft PR #1** på `feature/bfa351-impostor-foundation`. Den är en experimentell treplansprototyp och ska inte mergeas automatiskt som om den redan uppfyller Single-Plane-målet.
3. Utvecklingskod ska normalt gå via avgränsad PR med fel-/krav-ID, verifiering och review. Behåll aktiv PR när användaren ber det; skapa inte ny branch för varje litet test.
4. Pusha inte stora obevakade förändringar utan att ha granskat diff och risk för konflikt.
5. Vänta inte passivt på GitHub Actions och spamma inte statuspollning. Kör minsta relevanta tester, fortsätt med lösbara uppgifter och kör dyrare tester vid riktiga kvalitetsgrindar.
6. Om ett krav är tekniskt orealistiskt i Bforartists 3.5.1, visa konkret belägg, jämför alternativ och föreslå tydlig avgränsning – men ändra inte kravet tyst.
7. Rapporter ska särskilja observerad fakta, egen implementation, körda tester och okänd funktion.

---

## 15. Definition of Done – hela Simplify

En första fullständig release får godkännas först om följande checkpunkter är uppfyllda:

- [ ] Installerar, aktiverar, avaktiverar och kör i **Bforartists 3.5.1**.
- [ ] F-001–F-010 inklusive **äkta single-plane** är **VERIFIED** i riktig målapp.
- [ ] PBR-pipeline, depth editor och multi-slice har accepterade visuella tester.
- [ ] Single-, Tri- och Six-Plane fungerar enligt definierade kvalitetslägen.
- [ ] Atlasdelning, padding, ombakning, många objekt och join fungerar utan korruption.
- [ ] LOD är stabil vid kamerarörelser, animation och rendering.
- [ ] Save/reopen, uninstall och restore bevarar användarens projekt.
- [ ] Export finns och är verifierad i samtliga motorer som releasen **påstår** stödja; obligatoriska P3-exportmål kan endast undantas av användaren.
- [ ] Riktiga prestationsmätningar och realistisk jämförelse med originalet finns publicerade med ärliga avgränsningar.
- [ ] Inga öppna kritiska fel, otestade säkerhetsrisker eller regressionsbrott.
- [ ] Källkod, installations-ZIP, manual, testfixture, licens och ändringslogg motsvarar exakt release-commit.

**Projektets ordning är: korrekthet → kompatibilitet → dataintegritet → shader-/materialfidelitet → robusthet → prestanda → export → användarupplevelse.** All optimering som bryter korrekthet måste motiveras, mätas och vara ett explicit kvalitetsläge.

**Sanning före färdigflagga:** Om målet ännu inte är uppnått är rätt status *ofärdig*, även om Python-tester och GitHub Actions är gröna.
