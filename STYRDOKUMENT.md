# STYRDOKUMENT – Simplify för Bforartists 3.5.1
**Version:** 1.4 (styrande produkt- och teknikdokument)  
**Datum:** 2026-12-09  
**Repository:** https://github.com/Northsw-spec/Simplify  
**Masterprompt:** [MASTERPROMPT.md](MASTERPROMPT.md)  
**Gäller för:** hela produktlivscykeln från arkitektur och prototyp till release, export och underhåll.

> **Produktmål:** Simplify ska bli en komplett, pålitlig och **kvalitetsledande** impostor-generator i **Bforartists 3.5.1**, med uttrycklig ambition att **överträffa Imposter Cards/BCON26 både visuellt och funktionellt**. Tekniken från föredraget är en jämförelsebaslinje, **inte** ett tak för samplingar, djuprekonstruktion, shaderkomplexitet, källvyer, materialstöd, renderlägen eller nya funktioner. **Absolut första produktprioriteten är en helt mjuk orbit utan någon snapping alls.** Visuell fidelitet (texturer, ljus, skuggor, ocklusion, PBR och övriga detaljer) är **nästa prioritet, inte samma eller högre prioritet**. **EEVEE prioriteras alltid före Cycles inom båda stegen; EEVEE är den primära renderingsmotorn.** Korrekt rekonstruktion och därefter högsta verifierade bildfidelitet prioriteras framför att imitera referensens låga textursamplingskostnad; prestanda, resursgränser och användardata måste fortsatt hanteras ansvarsfullt.

**Viktigt:** Detta är en kravspecifikation, inte en beskrivning av färdig kod. En grön CI-körning bevisar inte att en visuell Blender-shader fungerar. Ord som "exakt", "identisk", "en draw call" och "snabbare" kräver mätdata.

---

## 0A. ABSOLUT PRODUKTMANDAT – P0-ORBIT UTAN SNAPPING FÖRE ALL BILDFIDELITET

**Beslut av projektägaren 2026-12-09. Överordnat alla tidigare formuleringar om bildkvalitet, shaderkostnad och funktionsordning. Inget mandat att sänka eller omtolka kravet utan ett nytt uttryckligt projektägarbeslut.**

1. **HÖGSTA, ABSOLUTA FÖRSTA PRIORITETEN (P0-ORBIT):** Användaren ska kunna orbitera helt mjukt och kontinuerligt kring Simplify-impostorn **totalt utan snapping**. Förbjudet: synliga hopp mellan riktningar, diskret frame-/tile-/face-switching, kontur-/orienteringspopping eller annan abrupt tidsmässig diskontinuitet. Gäller under fri orbit i 3D-vyn och animerad/renderad kamera, fulla varv, varierande höjd, kameraavstånd samt långsam och snabb rörelse i deklarerade stödda lägen.
2. **ANDRA PRIORITETEN (P1-BILDFIDELITET):** Först efter att P0-ORBIT lösts prioriteras stillbildens och ytornas kvalitet: texturåtergivning, geometridetaljer, ljus, skuggor, djup/ocklusion, PBR, reflektioner, normaler, alpha och övriga visuella egenskaper. Alla P1-förbättringar måste behålla P0-kontinuiteten.
3. **VIKTIG DISTINKTION SOM INTE FÅR MISSTOLKAS:** **”Visuell kvalitet på en mjuk orbit” är INTE en del av den senare P1-prioriteten när det gäller mjukheten själv.** Kontinuiteten och total avsaknad av snapping är P0 oavsett om felet manifesteras i siluett, textur, vinkelval, materialsampling eller en särskild bildruta. Om ett visuellt fel orsakar ett abrupt hopp är det **P0**. Statiska fidelitetsfel utan snapping hör till **P1**.
4. **BLOCKERANDE ACCEPTANS:** P0-ORBIT måste verifieras separat i **verklig Bforartists 3.5.1**: kontinuerlig 360°-rotation, delgradiga vinkelsteg över varje vygräns, variabel elevation och distans, långsamma/snabba rörelser, både viewport och renderad/animerad sekvens. Registrera jämförbara bilder/video och granska orientering, konturer och temporal kontinuitet bildruta för bildruta, inklusive gränsögonblick. Ingen observerbar snapping tolereras. En handfull stillvyer, endast genomsnittlig temporal residual, förbättrad IoU eller grön CI räcker **inte** som PASS.
5. **STOPPREGEL OCH ARBETSORDNING:** Så länge P0-ORBIT inte verifierats är den **öppen, blockerande och viktigast att lösa**. Ändra inte dess status till godkänd via bättre texturer, ljus eller skuggor. P1-forskning kan stödja P0-lösningen men får inte ersätta den. Om helt mjuk orbit inte kan visas ska status vara **FAILED / NOT VERIFIED** och ingen release eller påstådd måluppfyllelse ske. Det finns inget underförstått undantag.

---

## 0B. ABSOLUT RENDERINGSORDNING – EEVEE FÖRE CYCLES

**Projektägarbeslut 2026-12-09. Normativt för all fortsatt arkitektur, implementation, testning och releaseplanering.**

1. **EEVEE (`BLENDER_EEVEE`) i Bforartists 3.5.1 är alltid primär motor. Cycles är sekundär.** Prioritera EEVEE-stöd, korrekthet, prestanda och testning före motsvarande arbete i Cycles.
2. **P0-ORBIT är alltjämt absolut högsta produktkrav.** Uppnå och verifiera först **helt mjuk orbit utan snapping i EEVEE**; förbättra därefter **EEVEE-bildfidelitet i P1** (textur, ljus, skuggor, ocklusion, PBR). Cycles kan tillkomma som separat senare kompatibilitetsnivå men får inte blandas ihop med eller ersätta dessa krav.
3. **Inget Cycles-beroende får hindra eller försena EEVEE:** Arkitektur, shaderlösning, testgrindar och releaseplanering ska inte kräva Cycles-paritet för att gå vidare med EEVEE. Om backenddelning skapar en konflikt prioriteras korrekt EEVEE-beteende; dokumentera eventuell Cycles-begränsning.
4. **Verifiera i rätt motor:** EEVEE-P0-ORBIT och EEVEE-P1-BILDFIDELITET ska redovisas separat. Cycles-test ger aldrig EEVEE-PASS; Cycles-funktioner som inte testats ska heta NOT VERIFIED/NOT RUN. Säg inte att produkten stöder Cycles utan faktisk separat verifiering.
5. **Omfattning:** Detta styr motordisciplinen *inom* P0 och P1 och ändrar **inte** prioriteringen att mjuk orbit utan snapping alltid kommer före all fidelitetsutveckling.

---

## 0. Överordnat produktbeslut – kvalitet och funktionalitet utöver BCON26

**Beslutat av projektägaren 2026-12-09. Normativt för all fortsatt utveckling.**

1. **BCON26 är inte en begränsning.** Shadernodgraf, ett atlasuppslag, få samplingar, högst tre virtuella projektionssidor, ett draw call eller den ursprungliga addonens funktioner är **inte arkitektoniska begränsningar eller releasekrav**. Bevara sex obligatoriska orienteringsvyer som stabil grund men tillåt ytterligare vyer, djupskikt och beräkningsmetoder.
2. **Korrekthet och bildkvalitet före låg shaderkostnad.** Tillåt många fler textursamplingar, fler renderpass, iterativ ray marching, adaptiv sampling, flerlagrigt djup, bättre flervyefusion och PBR-bearbetning när de faktiskt ökar precisionen. En kvalitetsvinst ska inte backas bara för att en förenklad benchmark visar fler samplingar.
3. **Självständig teknik över originalets implementation.** Nya algoritmer och nya användarfunktioner ska aktivt utvecklas. Målet är förbättrad siluett, ocklusion, perspektiv, alpha, materialtrohet, reflektioner, skuggor och temporär stabilitet, inte pixelidentisk källkod eller samma shadertrick.
4. **Flera användbara kvalitetsnivåer.** Minst ett snabbt läge, ett välvaliderat högkvalitetsläge och anpassade/avancerade inställningar ska kunna väljas. Nuvarande utvecklingsprofiler med upp till 128 djupsteg är ett **implementationsintervall, inte projektets slutliga kvalitetstak**. Högre värden får införas efter dokumenterad validering.
5. **Bevisa förbättringar.** Jämför mot originalmodellens korrekta rendering och, när lagligt tillgänglig, mot referensaddonen. Testa flera slags geometri, komplexa material, långa kameraorbiter, när- och fjärrvyer, bildfel och tidsstabilitet. En högre steginställning kan försämra vissa vinklar och får därför inte beskrivas som automatiskt bättre.
   **Shaderarkitektur:** Undvik genererade duplicerade matematikgrenar och oanvända noder, faktorisera invarianta uttryck före samplingloopar och kapsla återanvändbar projektion. Färre noder är önskvärt men **inte** ett mål som får minska antal nödvändiga samplingar eller försämra bilden. Visa matematisk ekvivalens, visuella regressionstester och resurspåverkan. Skilj Blender-nodantal, Image Texture-noder, GPU-instruktioner och verkliga texturhämtningar. Från BCON26-videon är hela originalshaderns nodantal **okänt**.
6. **Resurssäkerhet krävs fortfarande.** Mät shaderkompilering, CPU/GPU-kostnad, atlasminne, VRAM och eventuella kraschrisker. Lägg till tydliga kostnadsprognoser, profilval, möjligheter att avbryta och säkra gränser. Ingen obegränsad shadergenerering, tyst dataskada eller out-of-memory som oavsiktligt normalläge.
7. **Överlägsenhet är ett utvecklingsmål, inte ett redan uppnått resultat.** Ange alltid vilka kvalitetsdimensioner och definierade tester som bevisar ett verkligt övertag. När direkt referenstest saknas ska 'bättre än Imposter Cards' stå som **inte verifierat**.

Beslutet gäller även om äldre kod eller dokument talar om en enda sampling, minsta geometrikostnad eller identiskt shaderbeteende. Sådana formuleringar beskriver i så fall **historiska referenstekniker**, inte nya begränsningar för Simplify.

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
- **Funktionsparitet:** motsvarande användarsynligt arbetsflöde och jämförbar funktionalitet i klart deklarerade lägen; **baslinje, inte slutmål**. Dokumentera dessutom nya funktioner eller väsentligt bättre funktioner som referensen saknar.
- **Visuell paritet:** kontrollerade A/B-renderingar ger fördefinierat godkänd avvikelse inom specificerat avstånd, material och synvinkel; det **överordnade målet är högre visuell kvalitet**, särskilt vid komplex geometri, nära kameror och perspektivförändring.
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
| Renderbakning | **EEVEE `BLENDER_EEVEE` i Bforartists 3.5.1 är primär och obligatorisk först**; Cycles är sekundär och verifieras separat först efter EEVEE-prioriterade mål |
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
| **F-000** | **P0 – högst av alla produktkrav** | **Fullständigt mjuk, kontinuerlig 360°-orbit utan snapping** i 3D-viewport och renderad/animerad kamera; inga diskreta vyskiften, tile-/face-popping, konturhopp eller andra tidsdiskontinuiteter oavsett långsam/snabb rotation, elevation och relevant kameraavstånd. **Kräver separat blockerande godkännande före P1-bildfidelitet.** | **T2-ORBIT** (riktig BFA 3.5.1, film/bildrutetest över alla vygränser och manuell verifiering) |
| F-001 | P0 | Installera/aktivera/avregistrera add-on utan dubbelregistrering eller kvarvarande handlers | T1 |
| F-002 | P0 | Analysera markering, evaluated mesh/modifiers, transform och bounds utan att ändra källmodell | T1, T3 |
| F-003 | P0 | Minst sex separata obligatoriska ortografiska renderingar (+X/−X/+Y/−Y/+Z/−Z) i dokumenterad ordning, korrekt orientering; extra/adaptiva vyer tillåtna | T1, T2 |
| F-004 | P0 | Fungerar för källmodell **utan original-UV**, från dess faktiska renderade utseende | T1, T2 |
| F-005 | P0 | Single-Plane med kameraberoende *volumetrisk/perspektivkorrigerad* rekonstruktion som möjliggör F-000 utan snapping; inte bara kameravänt foto eller kubsidesillusion. **Statisk detalj-/ocklusionsfidelitet vidareutvecklas efter F-000, som P1.** | T2-ORBIT, T2 |
| F-006 | P0 | Välj/sortera relevanta virtuella plan och eliminera uppenbart felaktig bak-/framsidesprojektion | T0, T2 |
| F-007 | P0 | UV-atlas för minst flera valda objekt; metadata/ID stöder packning, sampling och sparning | T0, T1 |
| F-008 | P0 | Bevara original, material, visibilitet och scens renderkonfiguration; säkert restore efter fel | T1, T3 |
| F-009 | P0 | Korrekt hantering av icke-uniform skala, rotation, negativ skala och numeriska gränsvärden | T0, T2, T3 |
| F-010 | P0 | Färdiga impostor-meshar och shader fungerar efter save/reopen utan aktiv add-on | T1 |
| F-011 | P1 | Tri-Planar med **tre fysiska plan** och validerad förbättring av skuggor/reflektioner där tillämpligt | T2 |
| F-012 | P1 | Six-Plane med **sex fysiska plan**, korrekt ordning/dubbelsidor och dokumenterad visningsfördel | T2 |
| F-013 | P1 | Bakning/kanalpackning för albedo, alpha, normal, roughness, metallic, AO och emission | T1, T2 |
| F-014 | P1 | Valbara kvalitetsprofiler, inklusive snabb preview, High/Ultra och anpassat djup-/samplingsantal; dokumenterad faktisk kvalitet och resursåtgång, utan BCON26-samplingstak | T1, T2, T4 |
| F-015 | P1 | Noggrann djupestimering via flera raycasts/samplingar och vid behov flervyefusion; hanterar hål, konkavitet, överlappande ytor och öppen mesh | T0, T2 |
| F-016 | P1 | Depth Editor för sex sidor och explicit offset/djup; ändringar överlever återöppning | T1, T2 |
| F-017 | P1 | Multi-Slice/parallax, flerlagrigt djup och korrekt per-pixel-ocklusion, med robust fallback vid osäkra träffar | T2, T3 |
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
| F-030 | P3 | Kvantifierad jämförelse av bildkvalitet, funktioner och prestanda mot originalmodell och tillgänglig referens; dokumentera uppnådda förbättringar utan ogrundade överlägsenhetsanspråk | T2, T4, T5 |
| F-031 | P1 | Djupmedveten adaptiv flervyerekonstruktion där enkla box-/triplanartekniker ger dubbelsiluetter, hål eller felaktig ocklusion | T0, T2 |
| F-032 | P1 | Höga användarstyrda shaderkvaliteter med mätbar effekt och tydligt redovisade samplings-, kompilations- och minneskostnader | T1, T2, T4 |
| F-033 | P2 | Säkert beräknings-/minnesskydd för avancerade kvalitetsnivåer, felavbrott och reproducerbar progress | T1, T3, T4 |
| F-034 | P3 | Redovisad, verifierad förbättring jämfört med referenstekniken på definierade kvalitets- eller funktionsdimensioner; inga påståenden utan A/B-underlag | T2, T4, T5 |
| F-035 | P1 | Shadergeneratorn återanvänder matematisk projektion och invarianta uttryck; bevarar definierad samplingsbudget med verifierad visuell likvärdighet i golden-fixtures | T0, T1, T2 |
| F-036 | P2 | Spårbar shaderdiagnostik: separata mått för totalt nodantal, Image Texture-noder, logisk samplingbudget, graf-/kompileringstid, faktiska GPU-mätningar där möjliga och visuell avvikelse | T1, T2, T4 |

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
3. Beakta de virtuella ortogonala sidor som referenstekniken använder, men stöd **fler vyer, flera djupskikt eller annan rekonstruktionsgeometri** när det förbättrar korrekta siluetter, ocklusion och perspektiv.
4. Sortera med deterministiskt djup/avstånd, provta/fusionera bilder och välj korrekt synlig yta; att förena UV-/sidesval före atlasuppslag är en möjlig optimering, **aldrig ett krav som får förstöra bildkvalitet**.
5. Sampla giltiga kanaler, beräkna alpha, normal och materiell respons, och hantera perspektiv och depth clipping.
6. Kompensera skala i nodeberäkningen – även icke-uniform/negativ skala – och prova kamerarörelse utan texturflimmer eller steg.
7. Definiera robust fallback när stråle och virtuellt plan är nästan parallella.

En användbar matematisk härledning för ray/plane är `t = dot(Q-P, n) / dot(V, n)`, `H = P + t V`; detta är **en härledning att verifiera**, inte bevis för originalkodens exakta ekvationer. Ha oberoende Python-referenstest för samma skärnings-/sorteringslogik som shadern. Verifiera med isolerade normal-/UV-/depth-visualiseringsmaterial.

### 6.2 Kvalitetslägen – kvalitet är primär optimeringsparameter
- **Preview/Low**: snabb återkoppling med deklarerat reducerad kvalitet; används inte som slutgiltigt bevis för bildfidelitet.
- **Standard/Medium**: kontrollerad balans för enklare scener, med verifierad normal-/PBR-hantering där funktionen stöds.
- **High**: kvalitetsorienterat standardläge med förbättrad djuprekonstruktion, perspektiv, siluett och synlighetsordning.
- **Ultra/Extreme/Custom**: betydligt fler textursamplingar, adaptiva steg eller högre djup-/bildupplösning är uttryckligen tillåtna. Nuvarande 8/16/32/64/96 + Custom 4–128 djupsteg är **prototypens tillgängliga intervall**, inte ett normativt framtida maxvärde.
- Fler steg är inte en garanti för bättre bild. Testa profilerna på många objekt och synvinklar; rapportera kvalitetsvinster **och** regressioner samt kompileringstid, renderkostnad och minnesbehov.
- Begränsa bara extrema inställningar av dokumenterade skäl som drivrutins-/GPU-gränser, krasch- och minnesrisker eller praktisk stabilitet, **inte** för att referensaddonen använder färre samplingar.
- Ange verkliga texturhämtningar per kanal/profil när de går att mäta. Ett enda texturuppslag eller draw call är **inte** ett krav. Delat material betyder inte automatiskt ett draw call.
- Strukturera beräkningarna så att upprepade provtagningssteg återanvänder axelval, strål- och UV-projektionskoefficienter, atlasposition, djupskala och andra invarianta deluttryck i stället för att duplicera hela nodkedjan. För `q(t)=p+t·d` kan beräkningar ofta faktoriseras till `u(t)=u₀+t·u₁`, `v(t)=v₀+t·v₁` och `z(t)=z₀+t·z₁`. Det är tekniska förslag, inte ett krav på identisk implementation i varje backend.
- **Nodkostnad ≠ samplingskostnad.** Följ utvecklingen med separata mått för noder och länkar, textursamplingsnoder, logiskt provtagningsantal, verklig GPU-kostnad där mätbar samt pixelavvikelser och artefakter. Jämför samma kvalitetsprofil och kamera före/efter. Godkänn inte visuellt sämre resultat som 'optimerat' enbart på grund av färre noder.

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

**Shaderrefaktorering:** Lägg till rena algebraiska ekvivalenstester som jämför förenklade uttryck med oberoende direktberäkning för alla sex riktningar, extrema koordinater och objekttransformer. Mät nod-/länkantalen vid fasta kvalitetsprofiler. Rendera exakt samma original/proxy-scen före/efter ändringen, jämför per vinkel och märk varje skillnad. Särskilj **godkänt grafbygge**, **visuell ekvivalens** och **uppmätt GPU-prestanda** i testprotokollet.



### 9.0 Separat blockerande acceptans – T2-ORBIT (F-000)

**T2-ORBIT körs i EEVEE i Bforartists 3.5.1 och genomförs/rapporteras före P1-fidelitetsgaten. Cycles-verifiering får inte ersätta eller försena EEVEE.** Bygg kamerasekvenser med ett helt 360°-varv och flera elevationsbanor, i både fri användarviewport och renderad kamera. Prova långsamma delgradiga steg, gränsvinklar mellan alla samplingsvyer, olika zoom/avstånd och olika hastigheter. Analysera *förändringen mellan intilliggande bildrutor* och leta efter diskreta steg i visad vy, orientering, kontur, alpha och andra plötsliga visuella växlingar; jämför med kontinuerligt rörelseindata. Dokumentera sekvenser, testmiljö, observerade fel och manuell granskning. **Noll observerbar snapping är acceptanskravet.** Mätvärden kan stödja kontrollen, men ett tröskelvärde för genomsnittlig bildkvalitet får aldrig kompensera för ett synligt hopp.

**Observera:** T2-ORBIT avser *rörelsens kontinuitet*, inte texturers skärpa, ljus, skuggor eller statisk ocklusionsfidelitet. Dessa ligger i P1, **så länge de inte orsakar snapping**; sådana diskontinuiteter är alltid P0. Varken fler vyer, interpolering eller förbättrad stillbild är ett fullgott substitut för den godkända orbitsekvensen.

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
- **Visuell kvalitet:** mät silhouette IoU, färgdifferens (vald metrisk definition), normal-/ljus-/djupavvikelse, alpha/ocklusion och temporal stabilitet. Testa varje kvalitetsprofil över flera vinklar, avstånd och geometrier. Definiera **per-fixture och per-avstånd** toleranser efter baseline; hitta inte på en universell pixelsiffra. Rapportera både förbättrade och försämrade vinklar vid högre samplingsantal.
- **Prestanda:** rapportera råa tider, shaderkompilering, spridning, bildkvalitet och minne. Högre kostnad accepteras när kvalitetsvinsten är verifierad och resursförbrukningen är användarstyrd/säker; en snabbare version är inte automatiskt bättre om bildresultatet försämras.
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
| **M1 – Kärnshader och absolut orbitkrav** | Äkta single-plane perspektivprojektion samt **F-000: helt mjuk orbit utan snapping i EEVEE**; testbar matematik | **T2-ORBIT PASS i riktig Bforartists 3.5.1 EEVEE**, plus T0/T2 för matematik och shader |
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
| Orbit visar diskreta vyskiften eller snapping trots bättre stillbildskvalitet | **Blockerande / P0** | **F-000/T2-ORBIT**: sammanhängande orbit, gränsvinkeltest, bildruta-för-bildruta samt visuell granskning före P1 |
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

- [ ] **F-000/P0-ORBIT VERIFIERAD FÖRST I EEVEE: helt mjuk orbit TOTALT utan snapping.** T2-ORBIT har passerat på riktig Bforartists 3.5.1 EEVEE med dokumenterad långsam/snabb 360°-orbitering, varierad elevation/distans, gränsvinkelgranskning och ingen synlig diskontinuitet. **Kan inte ersättas av P1-bildkvalitet.**
- [ ] Installerar, aktiverar, avaktiverar och kör i **Bforartists 3.5.1**.
- [ ] F-001–F-010 inklusive **äkta single-plane** är **VERIFIED** i riktig målapp.
- [ ] PBR-pipeline, depth editor och multi-slice har accepterade visuella tester.
- [ ] Single-, Tri- och Six-Plane fungerar enligt definierade kvalitetslägen.
- [ ] Atlasdelning, padding, ombakning, många objekt och join fungerar utan korruption.
- [ ] LOD är stabil vid kamerarörelser, animation och rendering.
- [ ] Save/reopen, uninstall och restore bevarar användarens projekt.
- [ ] Export finns och är verifierad i samtliga motorer som releasen **påstår** stödja; obligatoriska P3-exportmål kan endast undantas av användaren.
- [ ] Riktiga prestationsmätningar, kvalitetsprofiler och realistisk jämförelse med originalet finns publicerade med ärliga avgränsningar; dokumentera verifierade kvalitets-/funktionsförbättringar och markera ännu ej verifierade jämförelser.
- [ ] Shadergrafens resursprofil, återanvändbar matematik och visuella regressionstester är verifierade för relevanta lägen; ingen godtycklig gräns för referensens samplingar eller obevisad uppgift om originalshaderns nodantal används.
- [ ] Inga öppna kritiska fel, otestade säkerhetsrisker eller regressionsbrott.
- [ ] Källkod, installations-ZIP, manual, testfixture, licens och ändringslogg motsvarar exakt release-commit.

**Projektets bindande PRODUKTPRIORITET är: 1) P0: totalt mjuk orbit utan snapping → 2) P1: visuell kvalitet (texturer, ljus, skuggor, ocklusion, PBR m.m.) → 3) övrig funktionalitet, prestandaoptimering och export. Inom P0 och P1 gäller strikt motorordning EEVEE → Cycles.** Dataintegritet, Bforartists-kompatibilitet, säkerhet och robusthet är parallella obligatoriska tekniska ramar, inte ett argument för att flytta snapping från P0 till P1. **Mjukhetens visuella och temporala stabilitet tillhör ALLTID P0.** Referensens låga samplingskostnad begränsar aldrig val av korrektare metod. All optimering som försämrar kvalitet måste vara ett explicit, mätt och användarvalt kvalitetsläge.

**Sanning före färdigflagga:** Om målet ännu inte är uppnått är rätt status *ofärdig*, även om Python-tester och GitHub Actions är gröna.
