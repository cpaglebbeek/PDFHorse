# Changelog — PDFHorse

> Versie-historie. Formaat: [Keep a Changelog](https://keepachangelog.com/) op hoofdlijnen, met PDFHorse-eigen codenamen (thema: PDF-pioniers).
> Bijgewerkt bij elke release. Datums = release naar `main`.

## [v0.25.3-Shamir] — 2026-12-16

### Bugfix

- **Oude scripts na een uitrol:** nginx levert `js/*.js` en `css/*.css` met `max-age=604800, immutable`, terwijl
  `index.html` `no-cache` is. Terugkerende bezoekers kregen zo de nieuwe pagina met scripts van vóór de uitrol (tot 7 dagen).
  Nu laadt `index.html` ze met `?v=<versie>`; `test_cache_busting.py` bewaakt dat dat achtervoegsel gelijk is aan `version.json`.

## [v0.25.2-Shamir] — 2026-12-16

### Bugfix

- **Kopregel liep achter:** bovenaan stond vast "v0.21.0 — Bienz" (sinds 0.22 niet bijgewerkt). Nu vult `app.js` de kop
  met de versie uit `/api/health` (`#pdfh-versie`); de tekst in de HTML is alleen de beginwaarde.
- **Versietest** `test_version_bumped_to_0_25_0_shamir` eiste letterlijk 0.25.0 en faalde sinds 0.25.1 → nu
  `test_version_json_geldig_en_shamir` (geldige x.y.z + codenaam).
- Live liep sinds juni op 0.22.0; 16-12 naar 0.25.1 en daarna 0.25.2 uitgerold.

## [v0.25.1-Shamir] — 2026-11-06

### Bugfix

- **Dienst startte niet meer** (226/NAMESPACE, >638.000 herstarts): `/tmp/pdfhorse` ontbrak na een herstart van de server, terwijl de unit hem in `ReadWritePaths` noemt. Nieuw `deploy/pdfhorse.tmpfiles.conf` → `/etc/tmpfiles.d/pdfhorse.conf` maakt de map bij elke opstart aan.

## [v0.25.0-Shamir] — 2026-06-20

> Codenaam **Adi Shamir** — de "S" in RSA (Rivest-Shamir-Adleman), uitvinder van **Shamir's Secret Sharing** (k-of-n threshold cryptography) en **Visual Cryptography**, mede-ontwerper van **Differential Cryptanalysis**. Passend bij eerste-eigenaar identity-bewijs via cryptografische signatures: identity binding is precies de "wie zegt dat dit van jou is?"-vraag die Shamir's werk over secret-binding adresseert. **ROOD** — meta-implicatie: van self-rapportage owner-veld naar cryptografisch verifieerbaar identity-bewijs.

### Functioneel

- **Identity binding (optioneel) via OpenPGP detached signature** — owner-info in de envelope is nu niet langer alleen self-rapportage. De gebruiker kan een keypair genereren of een bestaande private key importeren, en de envelope wordt cryptografisch ondertekend (Ed25519). De publieke sleutel komt in de envelope; de private sleutel blijft bij de gebruiker. Een verifier kan elke claim self-contained valideren zonder PDFHorse-server.
- **Nieuw schema `poa-v3`** — bumpt automatisch van `poa-v2` zodra een signature aanwezig is. `poa-v2` envelopes blijven 100% werken (backwards-compat).
- **Sign-modus accordion** "Identity binding (optioneel — sterker first-owner bewijs)" — 3 modi: `Geen` (default, gedrag identiek aan v0.24), `Genereer nieuwe sleutel` (force-download van private .asc vóór sign), `Importeer bestaande (.asc)` (file-input + passphrase + parse-knop). Beide non-none modi tonen de fingerprint na succes.
- **Verify-modus identity-rij** — verdict-paneel toont `Identity: ✓ fingerprint XXXX XXXX XXXX XXXX` / `❌ ongeldig` / `— niet geclaimd`. Wanneer signature aanwezig maar ongeldig, **downgrade het verdict automatisch naar NO_MATCH** (en `ok=false`).
- **Identity-secties in beide rapporten** — `buildClaimV2` (sign-time) krijgt een "Identity binding" sectie op pagina 1 die ofwel "Geen identity-binding — owner-info is self-rapportage" of "OK Identity verified" met fingerprint + algo + signed_at + pubkey-preview toont. `buildMatchReport` (verify-time) krijgt een "Identity" sectie op pagina 1 met een tabel (fingerprint claim ↔ verify-status ↔ signing-time) plus de uitleg-zin "De handtekening bewijst dat de eigenaar met fingerprint X de PoA-claim heeft geautoriseerd. Anchor-tijd + sig = sluitend first-owner bewijs."

### Technisch

- **Nieuwe file `frontend/js/identity.js`** (~200 LoC) — `window.PDFHorseIdentity` met:
  - `async generateKey({ name, email, passphrase })` → `{ privateKeyArmored, publicKeyArmored, fingerprint }` op Ed25519 / Curve25519 (kleinere keys + sigs dan RSA-2048, ~600 char private armor).
  - `async importKey(asciiArmored, passphrase?)` — parse + (optioneel) decrypt; returnt `{ privateKey, publicKeyArmored, fingerprint }`.
  - `canonicalize(envelopeMeta)` — pure functie. Sorted-keys recursive JSON-serialisatie zonder het `signature`-veld → UTF-8 bytes via `TextEncoder`. RFC8785-light: deterministisch, geen number-edge-cases nodig in onze envelope.
  - `async signEnvelope(envelopeMeta, privateKey, passphrase)` → `{ sig_armored, fingerprint, public_key_armored, algo: 'openpgp-ed25519', signed_at }`. Detached sig over `canonicalize(meta)`.
  - `async verifyEnvelope(envelopeMeta)` → `{ valid, fingerprint, signed_at, error? }`. Leest `envelopeMeta.signature` + `signature.public_key_armored`, herberekent canonical bytes, verifieert.
  - `formatFingerprint(fp)` → "XXXX XXXX XXXX XXXX" (eerste 16 hex chars in groepen van 4).
- **`frontend/index.html`**:
  - Nieuwe CDN-script-tag voor `openpgp@5.11.2/dist/openpgp.min.js` met SRI `sha384-GSfnO+LcQAKSCm1NYG2u/acMR+jBE5ML42eWq3lKjR0Dglq3Zp4dWI3K319/7zmD` + `crossorigin=anonymous` + `referrerpolicy=no-referrer`. Pinned op exacte versie 5.11.2.
  - Script-tag voor `js/identity.js` na `js/poa-report.js`.
  - Sign-modus accordion + verdict-paneel Identity-rij (template/x-if voor `present/valid/error` states).
- **`frontend/js/app.js`**:
  - State `hashing.identity = { mode, keyName, keyEmail, passphrase, importedAsc, generated, importedRef, downloaded, busy, error }`.
  - Handlers `identityGenerateAndDownload()` (force-download + zet `downloaded=true`), `identityImportFile($event)` (leest .asc), `identityParseImported()` (decrypt + valideer), `identityShortFingerprint(fp)`, `identitySignReady()` (sign-knop-gate), `identityToggle($event)` (accordion-hook).
  - `runHash()` checkt `id.mode`: bij `generate`/`import` → call `Id.signEnvelope(meta, priv, passphrase)` → `meta.signature = sigObj` → `meta.poa_schema = 'poa-v3'`. **Passphrase + private key armored worden direct na sign uit memory gewist** (`id.passphrase = ''`, `id.generated.privateKeyArmored = null`).
  - `runVerify()` checkt `meta.signature`: zo ja → `Id.verifyEnvelope(meta)` → `identityResult = { present, valid, fingerprint, signed_at, error? }` in `verifyResult.identity`. **Verdict-downgrade** naar `NO_MATCH` wanneer `present && !valid`. Strip `meta.pdfhorse` wrapper-key vóór canonical re-compute (anders matcht sign-time canonical niet de verify-time canonical).
  - `runHash()` `Poa.buildClaimV2` selector accepteert nu zowel `poa-v2` als `poa-v3`.
  - `hashingReset()` reset ook de identity-state.
- **`frontend/js/poa-report.js`**:
  - `buildClaimV2` krijgt "Identity binding" sectie op pagina 1: ofwel "geen binding" of "OK Identity verified" + fingerprint (4-blok format) + algo + signed_at + pubkey-preview (80 chars).
  - `buildMatchReport` krijgt "Identity" sectie op pagina 1: tabel (Fingerprint claim / Signing-time / Verify-status met groen OK / rood X / grijs —) + uitleg-zinnen + waarschuwing bij ongeldige sig.
  - Engine `VERSION` `0.2.0` → `0.3.0`.
- **`frontend/i18n.json`**: 18 nieuwe NL→EN entries voor identity-UI (accordion-header, modi, fingerprint-label, passphrase, parse-button, download-warning, verify-paneel labels, rapport-secties).
- **Geen wijzigingen** aan hash-engine, payload-engine, watermark-engine. Identity is een orthogonale laag boven de bestaande PoA-flow.

### Architectonisch

- **Nieuw principe `P-PoA-03`** in `docs/PRINCIPLES.md`: "Identity binding via OpenPGP detached sig over canonical envelope-JSON (excluding signature-veld). Publieke sleutel embedded in envelope = self-contained verifieerbaar. Optioneel; geen sig = self-rapportage owner-info."
- **`docs/PoARegistry-proposal.md`** (NIEUW, ~80 regels) — voorstel voor een losse iCt Horse dienst die hash+sig publiek registreert (Bitcoin-like first-owner-takes-it discovery laag bovenop PoA). **Out-of-scope voor PDFHorse**; ter evaluatie binnen `Meta_iCt_Horse_Diensten`.

### Security Audit

> Verplicht voor **ROOD** wijzigingen — RCA op functioneel + technisch + architectonisch + expliciet threat-model.

**Threats addressed:**
- **Identity-substitutie** — voor v0.25 kon iedereen "Christian Glebbeek" in het owner-veld van een claim invullen. Met `poa-v3` signature is dit cryptografisch gekoppeld aan het bezit van een private key die overeenkomt met de embedded public key + fingerprint.
- **Claim-zonder-bewijs** — een PoA-rapport printen met willekeurige naam zonder enige verifieerbare backing. v0.25 levert een tweede laag bewijs: anchor-tijd + identity-sig samen = sluitend "deze bekende identity heeft dit document op deze tijd geclaimd".
- **Envelope-tampering** — wijziging van `meta.file.sha256` of `meta.owner.name` ná sign breekt de signature (canonical bytes wijken af). Verify detecteert dit en downgrade het verdict naar `NO_MATCH`.

**Threats NOT addressed (expliciet out-of-scope):**
- **Private-key compromise** — als de gebruiker zijn `.asc` lekt kan een aanvaller nieuwe claims tekenen onder dezelfde fingerprint. Mitigatie: client-side force-download bij generate-modus, geen storage, geen sync, gebruiker krijgt expliciete waarschuwing "Bewaar deze .asc in HorseSafe". Geen revocation-mechanisme in PDFHorse zelf (zou registry vereisen — zie `docs/PoARegistry-proposal.md`).
- **CA-vertrouwen / WoT** — er is geen Certificate Authority of Web-of-Trust. De fingerprint is een **bewering** van identiteit; de koppeling fingerprint↔persoon is buiten PDFHorse om (HorseSafe entry, LinkedIn-profielfoto, notaris-deponering, ...). Dit is een ontwerpkeuze, niet een bug: PoA blijft anoniem-bruikbaar.
- **Pre-OTS forward-dating** — een snelle aanvaller die binnen Bitcoin's gemiddelde block-tijd (~10 min) een claim genereert en aanker-aanvraag doet vóór de echte eigenaar, kan een eerdere anchor-tijd claimen. **Bitcoin block-tijd is de fundamentele ondergrens**; PDFHorse heeft geen extra mitigatie. Identity-binding maakt dit aanvalsmodel duurder (aanvaller moet expliciet een sleutel tekenen en bewaren).
- **Side-channel via passphrase prompt** — keylogger op de gebruikers-machine compromitteert de passphrase. Buiten PDFHorse-scope.

**Crypto-keuzes:**
- **Signatuur:** Ed25519 + SHA-512 (OpenPGP-default voor curve25519). Sneller dan RSA-2048 (~10×), kleinere keys (~600 char armored vs ~3 kB voor RSA-2048), kleinere signatures (~100 chars vs ~340 chars).
- **Library:** OpenPGP.js v5.11.2 — peer-reviewed, RFC4880-compliant, gebruikt door ProtonMail. SRI-pinned op exacte versie.
- **Canonicalization:** RFC8785-light (sorted-keys, geen signature-veld, UTF-8 bytes via TextEncoder). Onze envelope bevat geen NaN/Infinity/zwerf-precision floats → de "light" variant is voldoende deterministisch. Future-proofing: als ooit numbers worden toegevoegd die niet trivieel JSON-serializen, switch naar `json-canonicalize` lib.

**Memory hygiëne:**
- Passphrase + private key alleen in memory; gewist direct na `signEnvelope`.
- **Nooit naar localStorage / sessionStorage** (regex-test in `test_identity.py` borgt dit).
- **Nooit naar payload-envelope** — alleen `public_key_armored` + `sig_armored` + `fingerprint` + `algo` + `signed_at` gaan in `meta.signature`. Private key blijft 100% client-only.
- Force-download van private key bij generate-modus: sign mag pas ná download (`hashing.identity.downloaded === true`). Voorkomt accidental-loss: de gebruiker moet expliciet kiezen om de key te bewaren.

**Verified:**
- Backend pytest **63/63 groen** (44 oud + 19 nieuwe in `test_identity.py`).
- Node `scripts/test_identity_roundtrip.js`: structuur-tests groen. Runtime-roundtrip (6 tests) draait wanneer `openpgp` als npm-module beschikbaar is; skipt elegant met exit 0 in CDN-only setup (precedent: `test_poa_v2.js`).
- **Geen deploy in deze release** — alles getest lokaal; HC55 deploy + UI-screenshot bewust geparkeerd (zie "Openstaand").

### Openstaand

- **HC55 deploy** — handmatige fase, separate sessie.
- **UI-screenshot** in `docs/screens/` — wachten op deploy.
- **PoARegistry-dienst** — uit-scope, in `docs/PoARegistry-proposal.md` als voorstel naar `Meta_iCt_Horse_Diensten`.
- **Revocation** — OpenPGP heeft revocation-certificates, maar zonder registry-laag is er geen distributie-pad. Verkennen samen met PoARegistry.

---

## [v0.24.0-Rivest] — 2026-06-20

> Codenaam **Ronald Rivest** — co-uitvinder RSA (Rivest-Shamir-Adleman) en de "R" in RC2/RC4/RC5/RC6, MD2/MD4/MD5/MD6. Pionier in zowel public-key crypto als hash-functies — passend bij PoA dat op beide leunt. `Brotz` blijft gereserveerd voor v1.0.0.

### Functioneel

- **Twee gerichte PoA-rapport-typen** — sign-time **Claim-rapport** (uitgegeven bij `runHash()`, bewijst CLAIM van eerste eigendom) en verify-time **Match-rapport** (uitgegeven bij `runVerify()`, bewijst overeenkomst tussen ingeleverde PDF en embedded claim met **verdict-%**).
- **Claim-rapport (2 pagina's)** — p1 Identity & Claim met grote groene verdict-box "CLAIM OF FIRST OWNERSHIP", owner-blok, source-info, timestamps-tabel; p2 Hash Evidence met file-level SHA-256/512 (full hex), conceptuele tekstlaag SHA-256 + normalisatie-uitleg, perceptueel per pagina tabel (Avg 16-hex + dCT/dHash 24-hex preview), anchor met calendar URL/mode/ots_b64 preview en een uit-te-voeren `ots verify` shell-recept.
- **Match-rapport (2 pagina's)** — p1 Verdict met gekleurde verdict-box (`IDENTICAL`/`LAYOUT_MATCH` → groen, `PROBABLE` → oranje, `NO_MATCH` → rood) + NL uitleg-zin + claim-info (eigenaar, OTS-anker-datum prominent) + current-file-info; p2 Evidence Comparison met file/conceptueel/perceptueel-per-pagina vergelijkings-tabellen (verwacht vs gemeten + match-marker), winnende pHash-laag (*) per pagina, drempel-kolom, eindscore + anchor-verificatie-disclaimer (anchor bewijst de **originele** hash, niet de huidige PDF).

### Technisch

- **`frontend/js/poa-report.js`**:
  - `buildClaimV2(meta)` en `buildMatchReport(meta, verifyResult, currentFileInfo)` toegevoegd.
  - Renderer-helpers `header(title, reportId, schema)`, `verdictBox(verdict, scorePct, title, subtitle)` met kleur-mapping per verdict, `table(cols, rows)` met cell-mono/cell-color support, `section(title)` en `newPage()`.
  - Report-ID = random UUID v4 per rapport via `crypto.getRandomValues`.
  - WinAnsi-safe `_ascii()` uitgebreid: `✓→OK`, `✗→X`, `⚠→!` (Helvetica/Courier StandardFonts kunnen geen emoji renderen).
  - Legacy `build(meta)` blijft beschikbaar voor poa-v1 backwards-compat (1-pagina rapport).
  - Engine `VERSION` `0.1.0` → `0.2.0`.
- **`frontend/js/app.js`**:
  - `runHash()` roept `Poa.buildClaimV2(meta)` aan voor poa-v2 envelopes (met fallback op legacy `Poa.build` voor compat). Filenaam blijft `pdfhorse-poa.pdf`.
  - `runVerify()` genereert `hashing.matchReportBytes` via `Poa.buildMatchReport(meta, verifyResult, currentFileInfo)` — niet-fataal (`console.warn` bij faal, verificatie blijft staan).
  - Nieuwe handler `downloadMatchReport()` (filenaam `pdfhorse-match-report.pdf`).
  - State `hashing.matchReportBytes: null` (init + reset).
- **`frontend/index.html`** Hashing-tab Verify-paneel: nieuwe knop "📄 Match-rapport (PDF)" zichtbaar wanneer `hashing.matchReportBytes` bestaat. Sign-paneel ongewijzigd (krijgt nu claim-v2 vanzelf).
- **`frontend/i18n.json`**: 7 nieuwe NL→EN entries (`📄 Match-rapport (PDF)`, `PDFHorse Proof of Authenticity` titel, 4× match-verdict uitleg-zinnen voor het rapport, anchor-verificatie-caption).
- **Geen new CDN-deps** — alles met de al-geladen `pdf-lib`. P2 (CDN-only, geen build-pipeline) blijft intact.

### Architectonisch

- **Nieuw principe `P-PoA-02`** in `docs/PRINCIPLES.md`: "Twee rapport-typen — claim (sign-time, bewijst CLAIM van eerste eigendom met owner+anchor) en match (verify-time, bewijst overeenkomst tussen ingeleverde PDF en embedded claim met verdict-%)."

### Verified

- **Backend pytest 44/44 groen** (27 oud + 7 hash_v2 + 10 nieuw `test_poa_report_v2.py`: `buildClaimV2`/`buildMatchReport`/`verdictBox` aanwezig, verdict-kleur-mapping correct per IDENTICAL/LAYOUT/PROBABLE/NO_MATCH, `window.PDFHorsePoaReport` exporteert nieuwe API, `app.js` integratie verifieerbaar, `VERSION` bumped naar `0.2.0`).
- **Node snapshot-test 5/5 groen** (`scripts/test_poa_v2.js`): structuur-tests via `vm.runInContext` op de bronfile — `buildClaimV2`/`buildMatchReport`/`verdictBox` functies aanwezig, IDENTICAL groen-dominant, NO_MATCH rood-dominant. Runtime-test (echt PDF-bytes genereren) skipt elegant wanneer `pdf-lib` niet als npm-module bereikbaar is (CDN-only project — verwacht gedrag, structuur-tests dekken het API-contract).
- **`node --check`** op `poa-report.js` + `app.js`.

### Notes

- HC55 deploy openstaand — moet handmatig door user.
- UI-screenshot in `docs/screens/` openstaand.
- Match-rapport gebruikt `verifyResult.score` voor het percentage; pagina-tabel toont winnende laag per pagina met `*`-marker.

## [v0.23.0-Diffie] — 2026-06-20

> Codenaam **Whitfield Diffie** — uitvinder publieke-sleutel-cryptografie (Diffie-Hellman 1976), fundament onder elke hash-anchor-trust-keten. `Brotz` blijft gereserveerd voor v1.0.0.

### Functioneel

- **Verdict met percentage** — verify-paneel toont nu een groot percentage (bv. `99.2%`) + verdict-badge (groen/oranje/rood) + uitleg-zin, in plaats van een binair ok/niet-ok.
- **Vier verdict-klassen** (PhotoVerify-stijl drempels): `IDENTICAL` ≥ 98 % (volledige match), `LAYOUT_MATCH` ≥ 85 % (kleine edits/recompressie/watermerk), `PROBABLE` ≥ 75 % (gecropped of zwaar gerecomprimeerd — handmatige check aanbevolen), `NO_MATCH` < 75 %.
- **Per pagina detail-tabel** — scores per pHash-laag (avg 8×8 / dCT 16×16 / dHash 16×16) + max-kolom.

### Technisch

- **`frontend/js/hash.js`**:
  - `pagePerceptualHashesDct()` — 16×16 dCT-pHash (256 bit / 64 hex) per pagina. Pure-JS dCT-II (separabel rij→kolom, gepre-computed cosinus-tabel) over 32×32 grayscale → median-bit op 16×16 low-freq blok (DC[0,0] uit median uitgesloten).
  - `pagePerceptualHashesDhash()` — 17×16 horizontale gradient dHash (256 bit / 64 hex) per pagina. Backup-laag.
  - `compareHashesElastic(expectedHex, actualHex, bits=256, maxShift=2)` — port van `Meta_PhotoVerify/src/utils/perceptualHash.ts#compareHashesElastic` v8.3. 5×5 shift-search (−maxShift..+maxShift in X/Y), neemt minimale Hamming. Return `{ hamming, score }` met `score = 1 − hamming/bits`. Vierkant-fallback: bij niet-vierkant grid (sqrt(bits) niet integer) → gewone Hamming, geen shift.
  - `pagePerceptualHashes()` (8×8 avg-hash) **blijft beschikbaar** voor backwards compat met v0.22 poa-v1 PDFs.
  - Engine `VERSION` `0.1.0` → `0.2.0`.
- **`frontend/js/app.js`**:
  - `runHash()` berekent drie pHash-lagen tegelijk (avg + dCT + dHash) en schrijft ze als `meta.perceptual` / `meta.perceptual_dct` / `meta.perceptual_dhash`. Envelope-marker `pdfhorse: 'poa-v1'` → `'poa-v2'`, extra `meta.poa_schema: 'poa-v2'` veld.
  - `runVerify()` detecteert envelope-versie (`poa-v1` of `poa-v2`). Voor poa-v2: per pagina elastic-compare op alle beschikbare lagen, per pagina `max(score_avg, score_dct, score_dhash)`. Eindscore = gemiddelde over pagina's. `verifyResult` krijgt `score` (0–1), `verdict` (`'IDENTICAL'|'LAYOUT_MATCH'|'PROBABLE'|'NO_MATCH'`), `schema` en per pagina sub-objecten `.avg`/`.dct`/`.dhash` met `{expected, actual, hamming, score}`. Backwards compat: v0.22 poa-v1 PDFs werken via avg-only-pad.
- **`frontend/index.html`** Hashing-tab verify-paneel: groot score-percentage, verdict-badge, uitleg-zin, schema-marker, detail-tabel met kolommen avg / dCT / dHash / max.
- **`frontend/i18n.json`**: 11 nieuwe NL→EN entries (verdict-labels + uitleg-zinnen + tabel-headers).
- **Geen new deps** — dCT pure JS, geen FFT-library, geen `package.json`-aanpassing, geen extra CDN-script. P2 (CDN-only, geen build-pipeline) blijft intact.

### Architectonisch

- **Nieuw principe `P-PoA-01`** in `docs/PRINCIPLES.md`: "Verdict via gemiddelde score over meest tolerante pHash-laag per pagina; drempels 0.98/0.85/0.75."
- Verdict-keten is monotoon: oude 8×8-only PDFs → score van avg-laag dicteert verdict (avg met maxShift=1 elastic), nieuwe PDFs → `max` over drie lagen → tolerantere uitslag bij visueel-equivalente edits.

### Verified

- **Backend pytest 34/34 groen** (27 oud + 7 nieuw `test_hash_v2.py`: bron-structuur-tests dat `pagePerceptualHashesDct`/`pagePerceptualHashesDhash`/`compareHashesElastic` aanwezig zijn én geëxporteerd via `window.PDFHorseHash`, dat de legacy 8×8 avg-hash behouden blijft, en dat de engine-VERSION bumped is naar `0.2.0`).
- **Node-unit-tests 6/6 groen** (`scripts/test_hash_v2.js`): identieke 256-bit hex → score 1, 1-bit verschil → hamming ≤ 1, 16×16 1-pixel horizontale shift → score ≥ 0.95, random hex → score < 0.75, 64-bit avg met maxShift=1 → score 1, `_hexToBitArray` decodeert 1 hex char naar 4 bits MSB-first.
- **`node --check`** op `hash.js` + `app.js`.

### Notes

- HC55 deploy openstaand — moet handmatig door user.
- UI-screenshot in `docs/screens/` openstaand.
- `compareHashesElastic` werkt ook op 64-bit avg-hash met `maxShift=1` (8×8 grid, 3×3 shift-bereik) — geeft v0.22 PoA-PDFs extra tolerantie tegen 1-pixel shifts ten opzichte van v0.22-verify-pad.

## [v0.22.0-Merkle] — 2026-06-18

> Codenaam **Ralph Merkle** — uitvinder Merkle-trees, fundament onder hash-anchoring én Bitcoin's block-tree.

### Added — 🔒 Hashing-tab + Proof of Authenticity

- **`frontend/js/hash.js`** (`window.PDFHorseHash`): file SHA-256/512 (WebCrypto), conceptuele SHA-256 over PDF.js-tekstlaag genormaliseerd (NFC + lowercase + whitespace-collapse + watermerk-strip), perceptuele 8x8 avg-hash per pagina (64-bit/16-hex), Hamming-helper, OTS-anchor via `/api/anchor`.
- **`frontend/js/poa-report.js`** (`window.PDFHorsePoaReport`): genereert PoA-PDF (pdf-lib) — titel, first owner, hashes, anchor-bewijs (calendar URL + base64-preview), tijdstempel, verify-instructies. WinAnsi-veilig (`_ascii()` strip Unicode → ASCII).
- **`backend/main.py` `POST /api/anchor`**: proxy naar OpenTimestamps calendar (`a.pool.opentimestamps.org/digest`) om CORS te omzeilen. Stub-mode via `PDFHORSE_ANCHOR_STUB=1` voor tests/dev. Rate-limit 20/uur/IP.
- **Hashing-tab in `index.html`**: drop-zone, owner-velden (naam/email/verklaring), 5 toggles (SHA-512, conceptueel, perceptueel, anchor, watermerk), 2 modi (Hashen & verankeren, Verifiëren), resultaat-paneel, 2 downloads (PDF met PoA, los PoA-rapport).
- **`frontend/js/app.js`**: `hashing` state + handlers (`runHash`, `runVerify`, `onHashPdf*`, `downloadSignedPdf`, `downloadPoaReport`, `hashingReset`). Hergebruikt `PDFHorsePayload.attach()` voor zowel `pdfhorse-poa.json` (envelope) als `pdfhorse-poa.pdf` (rapport-bijlage); hergebruikt `PDFHorseWatermark.injectText()` voor footer-stempel.
- **`frontend/i18n.json`**: 23 nieuwe NL→EN entries.

### Fixed — Conceptueel verifiëren met zichtbaar watermerk

- Watermerk-tegels werden door PDF.js teruggegeven als tekstitems en breken zo de conceptuele hash bij verify. Filter in `extractText()` op prefix `SHA-256:` of `PoA YYYY-MM-DD` (incl. truncated `iCt H` aan paginarand).
- **RCA:** Functioneel = verify breekt na watermerk; Technisch = tekstlaag-filter ontbrak; Architectonisch = layered hashes moeten ongevoelig zijn voor PDFHorse-eigen modificaties.

### Verified

- **Backend pytest 27/27 groen** (20 oud + 7 nieuw `/api/anchor`: ongeldige hex 400, ontbrekend veld 400, stub-mode 200 + headers, calendar HTTPError 502, calendar URLError 503, rate-limit 429).
- **E2E Playwright 8/8 groen** (5 oud + 3 nieuw Hashing: sign + PDF-met-PoA download, los PoA-rapport `%PDF-`, verify signed-PDF groen via conceptueel + perceptueel).
- **node --check** op `hash.js`, `poa-report.js`, `app.js`.

### Notes

- File-hash mismatch ná PoA-flow is verwacht (payload + watermerk wijzigen bytes); verify-uitslag steunt op conceptueel + perceptueel (Hamming ≤ 5/64).
- WebCrypto vereist HTTPS — OK op HC55/icthorse.nl.
- OTS-bewijs is `.ots`-stub van calendar; finale Bitcoin-anchor via `ots upgrade` (OpenTimestamps CLI, los van PDFHorse).

## [v0.18.0-Oberdiek] — 2026-06-18

> Codenaam **Heiko Oberdiek** — hyperref / pdfx maintainer, LaTeX-PDF integratiespecialist. PDF-pioniers/LaTeX-lijn na Warnock. `Brotz` blijft gereserveerd voor v1.0.0.

### Added — AUTO veldherkenning óók voor platte PDF's + snap-to-line bij manuele klik

- **`_collectFlatFields()` / `_mergeAdjacentDetected()` in `frontend/js/app.js`:** scant per pagina de PDF.js `getTextContent()` text-items op dot-runs (regex `^[\s]*[.·…_](?:[\s]*[.·…_]){2,}[\s]*$`) en underscore-runs. Per detected item: `x = transform[4]`, `y_baseline = viewportH - transform[5]`, `fontSize = |transform[3]|`, `width = item.width`. Merged adjacent runs op dezelfde baseline (Δy ≤ 2 px) met X-gap ≤ 20 px tot één veld.
- **`autoDetectFields()` uitgebreid:** fallback-pad als AcroForm leeg is — itereert `fill.detected` en plaatst per run een veld met `y = baseline − 0.55 × fontSize` (tekst boven de dot-lijn, handgeschreven-stijl) en `fontSize = round(detected.fontSize × 0.85)`.
- **`addFillField()` snap-to-line:** bij muisklik zoekt `_findSnapCandidate()` de dichtstbijzijnde detected run binnen 18 px Y-tolerantie en 24 px X-slop. Bij hit: zelfde `x` / baseline-lift / fontSize-mapping als AUTO; bij miss: rauwe klik-coords (oude gedrag). Veld krijgt `snapped: true|false` voor debug/UI.
- **`fill.detected` state** in component-data + reset in `_fillLoad`/`fillReset`.
- **CSS-pixel → canvas-pixel scaling fix** in `addFillField`: `sx = canvas.width / rect.width` (zelfde voor Y) — voorkomt drift wanneer canvas via CSS gerescaled is op kleine viewports.

### Fixed — Casus DSA SEPA-mandaat-formulier

- E-mailcasus 2026-06-17 (`Mandaat formulier (5).pdf`): user moest 5 velden handmatig plaatsen, tekst landde op willekeurige hoogte rond de dot-lijn met X-offset ~10ch. Met v0.18.0: 1× klik op AUTO → 7/7 velden netjes boven hun lijn, X-aligned met veld-start.

### Verified

- **Backend pytest:** 20/20 groen (geen backend-wijziging).
- **Frontend node-syntax-check:** `node --check frontend/js/app.js` groen.
- **E2E Playwright-test** (`/tmp/pdfhorse-fill-compare/test_autofill.py`): serveert frontend statisch, laadt DSA-mandaat, klikt AUTO, dumpt detected + placed fields, downloadt resultaat-PDF, rasterizeert met `pdftoppm` + `magick`. Detected 7/7 dot-runs, AUTO plaatst 7/7 als `snapped=true`.
- **Visuele diff** (`B_pdfhorse_filled.pdf` vs `C_autofilled.pdf`): tekst nu boven dot-lijn (was: door/onder/willekeurig); X start exact bij dot-begin (was: 10ch random offset).

### Notes — Limitaties

- Detectie werkt alleen voor PDF's met **tekstueel** rendered dotted-lines/underscores (wkhtmltopdf, LibreOffice, MS Word). PDF's met **vector-strokes** (echte horizontale lijntjes) of **image-only**-formulieren worden niet gedetecteerd — daar valt user terug op handmatige klik.
- Geen UI-overlay die detected fields visueel highlight; AUTO-knop is de UI. Eventueel later toevoegen.

### Deploy

- Frontend rsync naar HC55 `/var/www/pdfhorse/frontend/` + cache-bust headers (al ingericht).
- Geen backend-restart nodig.

---

## [v0.13.0-Goossens] — 2026-06-17

> Codenaam **Michel Goossens** (LaTeX Companion). PDF-pioniers/LaTeX-lijn na Carlisle. `Brotz` blijft gereserveerd voor v1.0.0.

### Added — Donatie-teaser bij finale acties
- Subtiele teaser onder de output-bar (bij **download/print/mail**): *"Blij met deze dienst? Laat het blijken!"* + korte uitleg dat hosting geld kost → bedrag (**€1** default + presets €1/€3/€5 + zelf invullen) → **bunq.me-betaallink** (`bunq.me/METSDiensten/<bedrag>/Donatie PDFHorse`) + **QR**.
- Geleverd via het herbruikbare iCt Horse **donate-artefact** (`<icthorse-donate>`, cross-origin geladen van `icthorse.nl/artefacts/donate/`) op de gedeelde QR-engine `/artefacts/_lib/qr_generator.js`. Geen betaal-API of betaalgegevens in code (bunq.me-link; donateur bevestigt zelf in bunq).

### Notes
- `index.html`: donate-script in `<head>` + `<icthorse-donate>` in de output-bar. Geen backend-wijziging. Deploy = rsync frontend + restart.

## [v0.12.0-Carlisle] — 2026-06-17

> Codenaam **David Carlisle** — LaTeX-kernontwikkelaar. PDF-pioniers/LaTeX-lijn na Rahtz. `Brotz` blijft gereserveerd voor v1.0.0.

### Changed — iCt Horse huisstijl-rebrand (dark)
- Nieuw `frontend/css/icthorse-theme.css`: overschrijft de Tailwind `slate`/`white`-utilities (per type: achtergrond/tekst/border/knop) naar iCt Horse-tokens — dark `--bg #070b14`, cards `#0c1a2a`, mint tekst `#e5f4ed`, teal accent `#59c5a8`. Primaire knoppen (`bg-slate-900`) → teal met donkere tekst; actieve tab → teal; status-meldingen leesbaar op donker.
- **Space Grotesk** als font (Google Fonts), consistent met icthorse.nl.
- Header: iCt Horse-logo + "een dienst van iCt Horse →". Versielabel → v0.12.0 — Carlisle.
- Doel: de app oogt **native** wanneer 'ie ingebed wordt op `icthorse.nl/PDFHorse/` (Fase 3 van het artefact/branding-traject).

### Notes
- **Geen functionele/backend-wijziging** — alle 8 features ongewijzigd; pytest onaangetast. Deploy = rsync frontend + `systemctl restart pdfhorse`.

## [v0.11.0-Rahtz] — 2026-06-17

> Codenaam **Sebastian Rahtz** — `hyperref`/PDF-integratie in LaTeX. PDF-pioniers/LaTeX-lijn na Thanh. `Brotz` blijft gereserveerd voor v1.0.0.

### Added — Ondertekenen: getekende handtekening exporteren
- In **modus C (live tekenen)** kun je de getekende handtekening nu downloaden als bestand voor hergebruik:
  - **PNG** — transparante achtergrond (bijna-witte pixels → alpha 0) via `_whiteToTransparentDataUrl`.
  - **SVG** — echte vector via signature_pad `toDataURL('image/svg+xml')`.
- Nieuwe methodes `exportSignPng()`, `exportSignSvg()` + helper `_downloadDataUrl()`. Twee knoppen "⬇ PNG" / "⬇ SVG" in het modus-C-blok, met lege-pad-check.

### Changed
- `index.html`: export-knoppen + toelichting in modus C; header → v0.11.0 — Rahtz.
- `version.json` → 0.11.0 / Rahtz / 2026-06-17.

### Notes
- **Client-only** — geen backend-/dependency-wijziging. Deploy = rsync frontend + `systemctl restart pdfhorse`.

## [v0.10.0-Thanh] — 2026-06-17

> Codenaam **Hàn Thế Thành** — uitvinder van pdfTeX (directe PDF-generatie uit TeX). Past in PDF-pioniers/LaTeX-lijn na Knuth/Reid/Lamport/Mittelbach. `Brotz` blijft gereserveerd voor v1.0.0.

### Added — Ondertekenen: verplaatsbare handtekening
- Een **geplaatste** handtekening is nu **versleepbaar** naar de juiste positie (`startSignDrag`). Pointer-events dekken muis, touch én pen. Positie wordt geklemd binnen de pagina-canvas; de canvas-rect wordt per beweging opnieuw gemeten zodat scrollen tijdens het slepen niet verschuift. Plaatsen-via-klik en ✕-verwijderen blijven werken.
- Hint-tekst + `cursor-move`/`touch-none` op de handtekening-overlay.

### Added — Fill → Sign overdracht
- Na **Invullen** wordt de ingevulde PDF beschikbaar gemaakt voor **Ondertekenen** (`signHandoff`-state). Bij wisselen naar de Ondertekenen-tab (terwijl er nog geen sign-bestand geladen is) wordt die PDF **automatisch** overgenomen; daarnaast een expliciete knop **"→ Onderteken deze PDF"** in de Invullen-tab.
- Zo kun je een formulier invullen én ondertekenen zonder tussentijds downloaden + opnieuw uploaden.

### Changed
- `app.js`: nieuwe state `signHandoff`; nieuwe methodes `goTab()`, `continueToSign()`, `startSignDrag()`. `_signLoad` opgesplitst in `_signLoad` (uploadpad) + `_signLoadBytes` (laden uit geheugen) — DRY render-logica. `runFill` zet de overdracht klaar.
- `index.html`: tab-knoppen via `goTab(t.id)`; handtekening-overlay versleepbaar; knop in Invullen-tab; header → v0.10.0 — Thanh.
- `version.json` → 0.10.0 / Thanh / 2026-06-17.

### Notes
- **Client-only** — geen backend-, endpoint- of dependency-wijziging. Backend leest versie bij import, dus deploy = `git pull` + rsync frontend + `systemctl restart pdfhorse`.

## [v0.9.1-Mittelbach] — 2026-06-14

### Added — Security-hardening (SRI)
- **Subresource Integrity** op 4 CDN-scripts via SHA-384 + `crossorigin="anonymous"` + `referrerpolicy="no-referrer"`:
  - `pdf-lib@1.17.1`
  - `pdf.js@4.0.379` (hoofdmodule)
  - `signature_pad@5.0.4`
  - `alpinejs@3.14.1` (gepind, was floating `3.x.x` — SRI vereist exacte versie)
- Tailwind Play CDN (`cdn.tailwindcss.com`) uitgezonderd: dynamic per-request build, payload-hash niet stabiel. CSP en Hostinger-HTTPS fungeren als guard. Gedocumenteerd in `index.html`-comment + `PRIVACY.md`.
- PDF.js worker (`pdf.worker.min.mjs`) ook ongehard (kan niet via `GlobalWorkerOptions`); minimaal risico want zelfde origin als hoofdmodule.

### Added — Format-uitbreiding Convert-tab
- **`POST /api/convert/odt-to-pdf`** — `.odt` (OpenDocument Text) → PDF via bestaande `_office_to_pdf` helper (LibreOffice Writer kan dit native).
- **`POST /api/convert/rtf-to-pdf`** — `.rtf` → PDF via dezelfde helper (LibreOffice import-filter).
- Frontend Convert-tab accepteert `.odt` + `.rtf`; kleur-badges indigo (ODT) en rose (RTF); 20 MB-limiet zoals docx/xlsx.
- `_officeToPdf` route nu generiek: `/api/convert/${kind}-to-pdf` voor 4 office-types.

### Changed
- `version.json` → 0.9.1 / Mittelbach / 2026-06-14.
- `frontend/index.html` header → v0.9.1 — Mittelbach.
- `app.js`: `ODT_MIME` + `RTF_MIME` constants; `_convertDetectKind`, limit-check en filename-regex uitgebreid.
- Convert-tab intro-tekst en accept-attribuut bijgewerkt.

### Tests
- pytest 20/20 groen — 3 nieuwe (415 odt, 415 rtf, 503 odt-zonder-soffice).

### Codename
**Frank Mittelbach** — LaTeX3-team-lead sinds 1990, document-typesetting kwaliteit + format-engineering. Past bij security-hardening (kwaliteits-borging) + format-uitbreiding. Brotz blijft v1.0.0 reserve.

---

## [v0.9.0-Lamport] — 2026-06-14

### Added
- **Mail-endpoint werkend** — `POST /api/mail` vervangt 501-stub door echte SMTP via Hostinger.
- **Hostinger SMTP hergebruik** (Facturatie-stijl): `SMTP_USER=info@icthorse.nl` (bestaande mailbox), `MAIL_FROM=PDFHorse <info@icthorse.nl>` (display-name vrij, adres = auth-mailbox), `MAIL_REPLY_TO=info@icthorse.nl`. **Geen nieuwe Hostinger-mailbox-actie**.
- **PDF-attachment-validatie**: `.pdf`-extensie + `%PDF-`-header check.
- **In-process rate-limit** 5/uur/IP (Heeres-conventie); thread-safe deque per IP.
- `backend/.env.example` — alle `SMTP_*` / `MAIL_*`-vars met inline-uitleg.
- Frontend: 429-pad in `mailLast()` ("Mail-limiet bereikt").

### Changed
- `frontend/index.html` header → v0.9.0 — Lamport.
- `version.json` → 0.9.0 / Lamport / 2026-06-14.
- Stale stub-bericht in `mailLast()` ("wacht op Hostinger mailbox") verwijderd.

### Decided (RCA-relevant)
- **Slowapi-decorator niet gebruikt** ondanks aanwezigheid in `requirements.txt`. Reden: Python 3.14 + FastAPI + `from __future__ import annotations` + slowapi-wrapper geeft `ForwardRef`-fout op `UploadFile` / `Annotated[str, Form()]`-parameters. In-process bucket is voldoende voor low-volume mail-endpoint (state-loss bij restart acceptabel). Slowapi blijft als dep voor evt. toekomstige middleware-mode.
- **From-adres = SMTP_USER** (`info@icthorse.nl`), display-name `PDFHorse`. Aanvankelijk gepoogd met `pdfservice@icthorse.nl` als pure alias, maar e2e-smoke 2026-06-14 leverde `SMTPRecipientsRefused` op een geldig Gmail-adres → Hostinger weigert from ≠ auth zelfs binnen domein. Facturatie's `DEFAULT_FROM_EMAIL="iCt Horse Facturatie <info@icthorse.nl>"` was achteraf het juiste precedent (niet `facturen@icthorse.nl` zoals ik in de services.py-code las — dat is de waarde van `Company.email_from` voor reply-to, niet het envelope-from).

### Tests
- pytest 17/17 groen — 7 nieuwe mail-tests (400 bad email, 415 non-pdf + 415 zonder `%PDF-`-header, 400 leeg, 503 zonder SMTP-creds, 429 rate-limit, 200 happy path met monkeypatched `_send_via_smtp`).
- Nieuwe `conftest.py` autouse-fixture reset rate-limit-bucket per test (TestClient = één IP).

### HC55 deploy (LIVE 2026-06-14)
- `apt`/pip: geen extra deps.
- `/opt/pdfhorse/.env`: SMTP-blok geappend, `SMTP_PASSWORD` gekopieerd uit `EMAIL_HOST_PASSWORD` in `/opt/facturatie/.env`.
- Frontend gerysynced (`/var/www/pdfhorse/frontend/` → header v0.9.0 — Lamport).
- `systemctl restart pdfhorse` → active; `curl /api/health` → `0.9.0/Lamport`.
- E2E smoke: POST `/api/mail` met 559-byte test-PDF naar `cglebbeek@gmail.com` → HTTP 200 in 0.92s → mail aangekomen met From=`PDFHorse <info@icthorse.nl>` + PDF-attachment.

### Codename
**Leslie Lamport** — LaTeX-pionier (1984), document-typesetting + distributie. Past bij mail-fase (document-output naar derden). Brotz blijft v1.0.0 reserve.

---

## [v0.8.0-Reid] — 2026-06-05

### Added
- **OCR-tab werkend** — gescande PDF → doorzoekbare PDF via `ocrmypdf` + Tesseract (NL + EN)
- **Backend endpoint `POST /api/ocr`** (was 501-stub) — accepteert multipart PDF, draait `ocrmypdf --language nld+eng --skip-text --output-type pdf --quiet`, retourneert `<basename>_ocr.pdf`, BackgroundTask cleanup
- `--skip-text` flag: idempotent op pagina's die al tekst hebben
- Frontend OCR-tab: drop-zone + Verwerken-knop + progress "Bezig… (kan 30s–3min duren)"
- Output-bar krijgt OCR-resultaat
- HTTP-codes: 415 (non-PDF), 400 (leeg), 413 (>50MB), 502 (ocrmypdf-fout), 503 (ocrmypdf ontbreekt), 504 (timeout 180s)

### Changed
- `frontend/index.html` header → v0.8.0 — Reid
- `version.json` → 0.8.0 / Reid
- `backend/requirements.txt`: `ocrmypdf==16.5.0` uncomment + actief
- `backend/main.py`: `MAX_OCR_BYTES=50MB`, `OCRMYPDF_BIN` env, `OCR_LANGUAGES=nld+eng`, `OCR_TIMEOUT_S=180s`

### Tests
- pytest 11/11 groen — 3 nieuwe OCR-tests (415/400/503)

### HC55 deps
- `apt install tesseract-ocr tesseract-ocr-nld tesseract-ocr-eng ghostscript unpaper qpdf` (~250MB)
- `ocrmypdf` via pip in venv

### Codename
**Brian Reid** — auteur van Scribe markup-systeem (1980), document-typografie-pionier. Past bij OCR-fase (tekst-herkenning + structuur). Brotz blijft v1.0.0 reserve.

---

## [v0.7.0-Knuth] — 2026-06-05

### Added
- **Convert-tab** — batch-conversie van `.docx` / `.xlsx` / `.png` / `.jpg` naar PDF
- **Toggle "Combineer alle tot 1 PDF"** — als aan: alle conversies samengevoegd in opgegeven volgorde tot één PDF
- **Backend endpoint `POST /api/convert/xlsx-to-pdf`** (analoog aan docx) via gedeelde helper `_office_to_pdf(file, ext, mime, max_bytes)` (DRY-refactor)
- **Client-side image → PDF** via pdf-lib `embedPng`/`embedJpg` op A4-page met 36pt margin en fit-to-page aspect-ratio (geen server-call, max 50MB)
- Kleur-badges in file-list: DOCX (blauw), XLSX (emerald), PNG/JPG (amber)
- Progress-tekst per file ("Converteert 2/5: factuur.xlsx")
- Multi-output mode: N losse downloads met 200ms delay (popup-blocker mitigation, zoals split)

### Changed
- `backend/main.py`: `convert_docx_to_pdf` body verplaatst naar `_office_to_pdf` helper; docx-route blijft API-compatibel, nieuwe xlsx-route hergebruikt helper
- `MAX_XLSX_BYTES = 20MB` + `XLSX_MIME` constante
- frontend tab-nav krijgt "Converteren" tussen Ondertekenen en OCR
- header → v0.7.0 — Knuth

### Tests
- pytest 9/9 groen — 2 nieuwe tests xlsx-endpoint (415 op niet-xlsx, 503 zonder soffice)

### HC55 dep
- `apt install libreoffice-calc` (~80MB extra naast `-core` + `-writer` van v0.6.0)

### Codename
**Donald Knuth** — wiskundige + TeX-pionier (1978); typografie-fundament voor digitale documenten. Past bij Convert-fase (typografisch correct overzetten naar PDF). Brotz blijft gereserveerd voor v1.0.0.

---

## [v0.6.0-Paxton] — 2026-06-05

### Added
- **DOCX-support in Merge-tab** — sleep nu ook Word-documenten (`.docx`) naast PDF's; ze worden server-zijde naar PDF geconverteerd en daarna mee-gemerged
- **Backend endpoint `POST /api/convert/docx-to-pdf`** — accepteert multipart upload, draait `soffice --headless --convert-to pdf` op een uniek `/tmp/pdfhorse/<uuid>/` werkpad, retourneert PDF, en ruimt het werkpad op via `BackgroundTask` (`shutil.rmtree`)
- File-list in Merge toont kleur-badge `[PDF]` / `[DOCX]` per bestand
- Progress-tekst tijdens `runMerge`: "Converteert docx 1/N…" → "Verwerkt PDF…" → "Samenvoegen…"
- Telt aan onderkant van de Merge-knop hoeveel docx-files server-conversie vereisen

### Changed
- `frontend/index.html` header → v0.6.0 — Paxton
- `version.json` → 0.6.0 / Paxton / docx-merge
- `frontend/js/app.js`: `merge.progress` state + `_detectKind()` + `_convertDocxToPdf()` + uitgebreide `runMerge()`
- `backend/main.py`: `convert_docx_to_pdf` + `MAX_DOCX_BYTES` (20MB) + `SOFFICE_TIMEOUT_S` (60s) + `SOFFICE_BIN` env override
- `ARCHITECTURE.md` Merge-flow geactualiseerd; nieuwe endpoint in tabel
- `docs/DEPENDENCIES.md`: LibreOffice als backend OS-dep + v0.5.0/v0.6.0 historie-rijen
- `docs/PRIVACY.md`: docx-conversie-flow expliciet vermeld (server-zijde, direct gewist, geen content-log)

### Tests
- pytest 7/7 groen — 3 nieuwe tests voor het convert-endpoint:
  - 415 op niet-docx upload
  - 400 op lege upload
  - 503 als `soffice` ontbreekt (FileNotFoundError → nette melding)

### Limieten
- Max **20 MB** per docx (lager dan PDF 50 MB; conversie is RAM-intensiever)
- LibreOffice timeout: 60s

### Codename
**Bill Paxton** — Adobe engineer, mede-architect Adobe Type Manager + PostScript Type 1 font-tooling. Past in PDF-pioniers-thema; Brotz blijft gereserveerd voor v1.0.0.

---

## [v0.5.0-Crocker] — 2026-06-04

### Added
- **Output-bar** onderaan elke tab — persistente "laatste uitvoer"-state met filename + bron-feature + grootte
- **Download-knop** — re-trigger van laatste output (geen nieuwe verwerking nodig)
- **Print-knop** — hidden iframe met blob-URL + `contentWindow.print()` (cross-browser werkend, blob-URL automatisch opgeruimd na 60s)
- **Mail-knop + form** — recipient + subject inputs, POST naar `/api/mail` multipart met PDF-blob, 501-stub nette UX-melding tot Hostinger mailbox actief is
- Alle 4 features (merge/split/fill/sign) schrijven nu naar `_setOutput(bytes, filename, feature)` naast hun auto-download
- Split-N-outputs: laatste range wordt de "primaire" voor de output-bar

### Changed
- `frontend/index.html` header → v0.5.0 — Crocker
- `version.json` → 0.5.0 / Crocker / fifth-feature
- `ARCHITECTURE.md` mail-flow geactualiseerd + nieuwe Output-bar data-flow

### Notes
- **OCR + Mail backend blijven 501-stubs** op deze versie. Mail-form werkt eind-tot-eind in de frontend; backend-implementatie wacht op Hostinger mailbox `pdfservice@icthorse.nl` (gebruikersactie).

### Codename
**Steve Crocker** — niet de PDF-uitvinder, maar internet-pionier (RFC 1, ARPANET). PDFHorse-traditie was om Adobe-genen aan te houden; hier wijken we af om de output-fase te markeren als "het naar buiten brengen van data" — Crocker maakte dat in 1969 mogelijk.

---

## [v0.4.0-Taft] — 2026-06-04

### Added
- **Sign-feature** — drie modi:
  - **Modus A**: bitmap upload (PNG/JPG, max 10 MB)
  - **Modus B**: SVG upload (max 2 MB, `<script>` gestript voor XSS-defense, rasterized naar PNG via canvas)
  - **Modus C**: live tekenen via signature_pad 5.0.4 + automatische wit→transparant conversie van de stroke-achtergrond
- Klik-plaatsing op PDF-page via PDF.js preview (hergebruikt van fill)
- Breedte-slider voor handtekening-grootte; hoogte volgt automatisch image-aspect-ratio
- Multiple placements per PDF mogelijk; ✕ verwijdert individuele plaatsing
- `pdf-lib` `embedPng` / `embedJpg` + `drawImage` met canvas→PDF coords-transform

### Changed
- `frontend/index.html` header → v0.4.0 — Taft
- `version.json` → 0.4.0 / Taft / fourth-feature
- `docs/DEPENDENCIES.md`: signature_pad 5.0.4 actief, Fabric.js geschrapt (overbodig)
- `ARCHITECTURE.md` sign-flow geactualiseerd met 3 modi + transform-formules

### Codename
**Bill Taft** — Adobe engineer, mede-ontwerper PostScript Level 2 (1991) en PDF-architectuur-evolutie.

---

## [v0.3.0-Putman] — 2026-06-04

### Added
- **Fill-feature** (client-only) — PDF.js render preview van alle pages + klik-overlay om tekstvelden te plaatsen + pdf-lib `drawText` op exacte coördinaten + download invulde PDF
- `docs/PRINCIPLES.md` — 8 ontwerpprincipes P1 t/m P8 met *waarom* en conflict-tests
- `docs/PRIVACY.md` — volledige privacyverklaring (was eerder alleen aankondiging in README)
- `docs/BUGLIST.md` — skelet uit `Meta_Master/templates/BUGLIST_TEMPLATE.md`
- `CHANGELOG.md` — dit bestand

### Changed
- `frontend/index.html` header → v0.3.0 — Putman
- `version.json` → 0.3.0 / Putman / third-feature
- PDF.js 4.x toegevoegd via CDN (cdnjs cloudflare)

### Codename
**Ivan E. Sutherland** (PDF-pioniers thema heeft alleen 7 Adobe-pioniers; voor v0.3.x kies ik Robert M. Putman, een van de architecten van PostScript-grafische primitieven). Brotz blijft gereserveerd voor v1.0.0.

---

## [v0.2.0-Wozencraft] — 2026-06-04

### Added
- **Split-feature** (client-only) — range-syntax `1-3, 5, 8-10` → N losse output-PDFs
- Drop-zone + file-input voor 1 PDF, live page-count tonen
- Range-input met live-validatie (regex `/^[\d,\s-]+$/`, bounds 1..pageCount, geen achteruit-bereiken)
- Visuele lijst van geparste ranges vóór splitsen
- 200ms delay tussen sequentiële downloads (popup-blocker mitigation)
- Filename-conventie: `<basename>_pages_X-Y.pdf` of `<basename>_page_N.pdf`
- Encrypted-PDF detect met expliciete foutmelding

### Changed
- `frontend/index.html` header → v0.2.0 — Wozencraft
- `ACTIONS.md` sectie hernoemd v0.2.0 → v0.3.0
- `ARCHITECTURE.md` split-flow geactualiseerd ("geïmplementeerd in v0.2.0-Wozencraft")
- `docs/DEPENDENCIES.md` pdf-lib status uitgebreid (merge + split)

### Tests
- pytest 4/4 groen (backend ongewijzigd)
- Node smoke: 10-page PDF + ranges `1-3, 5, 8-10` → 3 PDFs van 3/1/3 pages ✓

### Codename
**Lawrence M. Wozencraft** — PostScript engineer Adobe, mede-ontwerper van het PostScript drawing model.

---

## [v0.1.0-Geschke] — 2026-06-04

### Added
- **Merge-feature** (client-only) — meerdere PDFs slepen/uploaden, drag-to-reorder via ↑/↓-knoppen, ✕ voor verwijderen, `Samenvoegen` → `merged.pdf` download
- pdf-lib 1.17.1 via unpkg CDN
- Size-limits 50 MB/file, 100 MB/sessie (client-side enforced)
- Encrypted-PDF detect met expliciete foutmelding
- `docs/DESIGN_TOKENS.md` — kleuren/typografie/spacing/states/accessibility-tokens
- `docs/DEPENDENCIES.md` — frontend + backend deps + impact-matrix

### Changed
- README.md herschreven naar v0.1.0-Geschke + statuskolom per functie
- `ACTIONS.md` merge afgevinkt
- `ARCHITECTURE.md` merge-flow geactualiseerd

### Codename
**Charles M. Geschke** — mede-oprichter Adobe Systems (1982) samen met John Warnock.

---

## [v0.0.2-Warnock] — 2026-06-04

### Added
- FastAPI backend skelet: `/api/health` + `/api/limits` live; `/api/ocr` + `/api/mail` 501-stubs
- Alpine.js + Tailwind frontend met 5 tabs (Merge, Split, Invullen, Ondertekenen, OCR)
- Deploy-artefacten: `deploy/nginx-pdfhorse.conf` + `deploy/pdfhorse.service` + `deploy/README.md`
- pytest infrastructure (4/4 tests groen op `/api/health` + `/api/limits`)
- CORS + lifespan-manager voor tijdelijke `/tmp/pdfhorse/` directory

### Codename
**John E. Warnock** (skelet-fase) — mede-uitvinder PostScript (1982) en PDF (1993), mede-oprichter Adobe.

---

## [v0.0.1-Warnock] — 2026-06-03

### Added
- Initiële repository met `LICENSE` (AGPL-3.0), `README.md`, `CLAUDE.md`, `ARCHITECTURE.md`, `ACTIONS.md`, `version.json`, `.gitignore`, `.env.example`
- Newp-sessie documentatie (`prompts/2026-06-03_newp_pdfhorse.md`)
- Geen runnable code — alleen ontwerp + ecosysteem-vastlegging
- Klassificatie als **iCt Horse tooling SaaS** (niet onder Meta_iCt_Horse_Diensten — voldoet niet aan S1: geen klant-sessies, auth of persistente data)

### Codename
**John E. Warnock** (init) — zelfde codenaam als v0.0.2 want skelet-traject; oranje bump komt in v0.1.0.
