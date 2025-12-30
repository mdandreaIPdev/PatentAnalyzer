# Origin Knowledge > Searching

## Search Language

---

### Boolean Operators

Boolean Operators: **AND**, **OR**, and **NOT** define relationships between keywords and/or fields.

- **AND**  
  Combines keywords or queries where **ALL** conditions must be true.

- **OR**  
  Combines keywords or queries where **ANY** condition must be true.

- **NOT**  
  Combines keywords or queries where the conditions following the operator are **NOT** true.

#### Examples using AND Operator:
1. `(engine AND gear)` - Both *engine* and *gear* must appear in the specified text area.  
2. `1 AND 2` - Query 1 and query 2 must both be true.

#### Examples using OR Operator:
1. `(engine OR gear)` - Either *engine* or *gear* (or both) keywords must appear in the specified text area.  
2. `1 OR 2` - Query 1 or query 2 (or both) must be true.

#### Examples using NOT Operator:
1. `(engine NOT gear)` - *Engine* must appear but *not gear* in the specified text area.  
2. `7 NOT 1` - The criteria of query 7 must be true but not the criteria of query 1.

---

### Searching Boolean Operators as Keywords

- Add quotation marks `""` to search for Boolean Operators as keywords.

---

### Truncation Symbols

- Use truncation to find keyword plurals or derivatives of words.

- `*` - Unlimited left or right-hand truncation  
  Use the asterisk on the left and/or right-hand side of the keyword to add zero or more characters.

- `_` - Optional delimiter  
  Searches keyword delimiter variations: space, punctuation (e.g., hyphen), or no delimiter.

#### Examples:
- `TA=(do "not" rust)` searches for the phrase *do not rust* in the title and abstract section.
- Left-hand truncation: `*tropic` finds *isotropic*, *hepatotropic*, *anisotropic*, etc.  
- Right-hand truncation: `electric*` finds *electric*, *electrical*, *electricity*, etc.

---

### Single Character and Optional Character Wildcards

- `?` - Exactly one character anywhere in the keyword.  
- `!` - Optional character anywhere in the keyword.

---

### Fuzzy Searching

- `%` - Fuzzy search allows for a maximum of one difference (insertion, deletion, substitution, transposition) after the stem. Two `%` characters allow two edits.

---

### Stemming

- Use `~` or `#` to extend a search to cover grammatical variations.

#### Examples:
- `poly_ethylene` finds *polyethylene*, *poly-ethylene*, *poly ethylene*.  
- `ear?` finds *ears*, *earn*, etc.  
- `colo!r` finds *color*, *colour*, etc.  
- `colo%r` finds *color*, *colour*, *colon*, *colore*, etc.

---

### Keyword Commands

- `|N` - Minimum keyword frequency: requires a keyword to occur at least N times (max 10 per publication).  
  Example: `TAC=(artificial intelligence|5)` finds records where *artificial intelligence* appears at least 5 times in title, abstract, and claims.

- `ANYN` - Minimum keyword match: finds records containing N or more matching keywords from the query.  
  Example: `ANY2 (copper OR silver OR gold OR molybdenum OR palladium)` finds records containing any 2 or more of these keywords.

- `^` - Boost keyword relevance: multiplies the score associated with part of the query (e.g., `motorcycle^10` increases priority).

---

### Concept Searching

- Use `$` before a keyword to find related terms based on subject matter (e.g., diseases, chemicals).  
  Example: `TI=($sinusitis)` finds *sinusitis*, *sinus headache*, *sinus infection*, etc.

---

### Proximity Operators

Control how close keywords appear and in what order.

- `Wn` - Within n words, any order.  
- `WFn` - Within n words, **in this order** (forward).  
- `WP` - Within the same paragraph.  
- `SPACE` - Adjacent in the specified order.

#### Examples:
- `(golf W3 glove)` - *golf* within 3 words of *glove*, any order.  
- `(drive WF3 train)` - *drive* within 3 words before *train*.  
- `(ferment WP chamber)` - *ferment* within the same paragraph as *chamber*.  
- `(motor engine)` - *motor engine* must appear together in order.

- Combining NOT with proximity:  
  Example: `TA=(solar NOTW6 panel)`

---

### Text Field Search Codes

| Field                   | Code     | Example                      |
|-------------------------|----------|------------------------------|
| Abstract                | AB       | `AB=(laser)`                 |
| Claims                  | CL       | `CL=(engine AND gear)`       |
| Description             | DSC      | `DSC=(green tea)`            |
| Examples                | EX       | `EX=(hydrogen)`              |
| Full-Text               | FT       | `FT=(iron)`                  |
| Title or Abstract       | TA       | `TA=(crane%)`                |
| Title, Abstract, Claims | TAC      | `TAC=(laser W2 dis?)`        |
| Title                   | TI       | `TI=(power AND line)`        |
| Same Paragraph Full-Text| SP       | `SP=(power AND line)`        |
| First Claim             | FIRSTCL  | `FIRSTCL=(sulphuric acid)`  |
| Independent Claims      | INDCL    | `INDCL=(3D print*)`          |
| Figure Description      | FIGDSC   | `FIGDSC=(electr* micro*)`    |

---

### Text Field Modifiers

- `A` prefix: searches original + machine-translated text.  
  Example: `ATACWO=(golf w3 glove)`

- `MT` prefix: searches only machine-translated text.  
  Example: `MTTAC=(golf w3 glove)`

- `CC` suffix: restrict search to a specific country code.  
  Example: `TACWO=(golf w3 glove)`

- `_LC` suffix: restrict search to original text by language code (ISO 639-1).  
  Example: `FT_CN=(激光)` - searches Chinese documents.

Modifiers can be combined.

---

### A.I. Search

- Default returns 100 results:  
  `AI=("insert text")`

- Specify number of results (up to 10,000):  
  `AI=("insert text", n)`

---

### Name Search

- **Patent Assignee (PA):** searches all assignee fields including probable, original, standardized, and non-standardized.  
- **Ultimate Owner (UO):** full portfolio owned by a company and subsidiaries.

- Names are automatically extended:  
  Example: `PA=(Apple)` finds *Apple Inc*, *Apple Computer Inc*, etc.

---

### Assignee Field Search Codes

| Field                          | Code     | Example                     |
|--------------------------------|----------|-----------------------------|
| Patent Assignee                | PAPA     | `PAPA=(Siemens OR 西门子)`  |
| Original Patent Assignee       | PAOPAO   | `PAOPAO=(Apple)`            |
| Standardised Patent Assignee   | PAEPAE   | `PAEPAE=(General Electric)` |
| Exact Patent Assignee          | PAX      | `PAX=(Colgate Palmolive)`   |
| Probable Patent Assignee       | PPAPPA   | `PPAPPA=(Intel)`            |
| Exact Probable Patent Assignee | PPAX     | `PPAX=(Apple Inc)`          |
| Ultimate Owner                | UOUO     | `UOUO=(SamsungElectronics)` |
| Exact Ultimate Owner          | UOX      | `UOX=(Pfizer Inc)`          |

---

### Inventor Name Search

| Field              | Code  | Example                             |
|--------------------|-------|-----------------------------------|
| Inventor           | INV   | `INV=(Richard W2 Schulze or アシフ)` |
| Standardised Inventor| INE  | `INE=(James W2 Watt)`              |

*Note: Use proximity operators to handle name order issues.*

---

### Agent Name Search

| Field         | Code    | Example                  |
|---------------|---------|--------------------------|
| Agent Name & Address | AG      | `AG=(London AND UK)`     |
| Agent Name Only      | AGNAM   | `AGNAM=(Marks “and” Clerk)` |

---

### Number Search

Search application, publication, and priority numbers.

| Field             | Code | Example                  |
|-------------------|------|--------------------------|
| Application Number | APA  | `APA=(US19980131185)`    |
| Publication Number | PN   | `PN=(US4500001)`         |
| Priority Number    | PR   | `PR=(WO2016US46409)`     |

---

### Patent Type Search

| Type          | Code      | Example               |
|---------------|-----------|-----------------------|
| Design        | Design    | `Design=(yes)`        |
| Design w/ CC  | Design=(CC) | `Design=(CN)`       |
| Utility Model | Utility   | `Utility=(yes)`       |
| Utility w/ CC | Utility=(CC) | `Utility=(CN)`      |
| Plant         | Plant     | `Plant=(yes)`         |
| Plant w/ CC   | Plant=(CC) | `Plant=(US)`          |

---

### Date Search

- Format: `YYYY`, `YYYYMM`, or `YYYYMMDD`  
- Use `>`, `<`, `=`, and ranges with `:`  
- Use `NOW`, `NOW-Xd`, `NOW-Xm`, `NOW-Xy` for relative dates.

| Date Type           | Code   | Example                      |
|---------------------|--------|------------------------------|
| Application Date    | AD     | `AD>2010`                   |
| Publication Date    | PD     | `PDEP=(2011:2021)`          |
| Priority Date      | PRD     | `PRD=(2018)`                |
| Earliest Priority   | EPRD   | `EPRD>=2015`                |
| Expected Expiry Date| EED    | `EED>20300101`              |

- Add country code suffix for country-specific date searches, e.g., `ADCC=(...)`

---

### Jurisdictions & Publication Codes

| Field               | Code   | Example                 |
|---------------------|--------|-------------------------|
| Priority Country    | PRC    | `PRC=(DE)`              |
| Earliest Priority Country | EPRCC | `EPRCC=(JP)`         |
| Publication Country | CC     | `CC=(JP OR WO)`         |
| Kind Code           | KD     | `KD=(USS1)`             |
| Designated States   | DS     | `DS=(FR OR GB OR CA)`   |

---

### Classification Search

| Classification System          | Code    | Example                        |
|-------------------------------|---------|--------------------------------|
| Cooperative Patent Classification | CPC   | `CPC=(B02C1)`                 |
| CPC Main Inventive             | MAINCPC | `MAINCPC=(B60L53/16)`          |
| CPC Inventive                 | CPCI    | `CPCI=(B60L53/18)`             |
| International Patent Classification | IPC   | `IPC=(F02C7/20)`              |
| IPC Main Inventive            | MAINIPC | `MAINIPC=(H01R13/639)`         |
| IPC Inventive                | IPCI    | `IPCI=(H01R13/629)`            |
| Japanese F-Index             | JCI     | `JCI=(G06F9/00/320/A)`         |
| Japanese F-Terms             | JCT     | `JCT=(2H091/FA14)`             |
| Locarno Classification       | LCLC    | `LCLC=(21/23)`                 |
| US Classifications           | UC      | `UC=(156/127)`                 |
| All Classifications          | SC      | `SC=(B60G17)`                  |

- Combination C-sets can be searched with commas (equivalent to `WF1` proximity).

---

### Citations Search

| Citation Type               | Code    | Example                              |
|-----------------------------|---------|------------------------------------|
| Backward & Forward Citations| CTA     | `CTA 2` or `CTA=(CPC=(A01B13/08))` |
| Forward Citations           | CTF     | `CTF 5` or `CTF=(TA=(solar AND panel))` |
| Backward Citations          | CTB     | `CTB 3` or `CTB=(PA=(Intel))`        |
| Forward Citations for a specific publication | CTFPN | `CTFPN=(US4500001)`              |

- Examiner categorized citations: add category code at end (e.g., `CTAX`, `CTBY`, `CTFA`).

- Number of backward citations: e.g., `FT=(wingless aircraft) and NCTB>5`

---

### Citation and Rejection Codes

| Citation Code | Description                                    | Example                          |
|---------------|------------------------------------------------|--------------------------------|
| CTBCODE       | Backward citation with specific citation code | `CTBCODE=(NOV) and PA=(moderna)` |
| CTFCODE       | Forward citation with specific citation code  | `CTFCODE=(OBV) and UO=(pfizer)`  |
| CTB_insert    | Backward citations with citation code in result set | `CTB_EX=(TAC=(crane))`         |
| CTF_insert    | Forward citations with citation code in result set  | `CTF_NOVOBV=(PA=(samsung))`    |
| CTA_insert    | Backward & forward citations with code in result set | `CTA_AP=(UO=(unilever))`        |

---

### Citation Codes

| Code      | Description                                         |
|-----------|-----------------------------------------------------|
| AP        | Applicant citations                                 |
| TP        | Third-party citations                               |
| EX        | Examiner citations                                 |
| EXTP      | Examiner or third-party citations                   |
| NOV       | Novelty citations                                  |
| OBV       | Obviousness citations                              |
| NOVOBV    | Novelty and obviousness citations                   |
| 102       | Novelty (US only)                                  |
| 103       | Obviousness (US only)                              |
| 102103    | Novelty and obviousness (US only)                   |
| A         | Technological background                            |
| D         | Document cited in application                      |
| EE        | Earlier patent document but published after filing  |
| I         | Prejudicing novelty                                |
| L         | Document cited for other reasons                   |
| O         | Non-written disclosure                             |
| P         | Intermediate document                              |
| T         | Theory or principle underlying invention           |
| X         | Particularly relevant if taken alone               |
| Y         | Particularly relevant if combined with another doc |
| NF        | Document cited in non-final rejection (US only)   |
| NR        | Document cited in final rejection (US only)       |

---

### Citation Origin Codes

| Code   | Description                                        |
|--------|---------------------------------------------------|
| 115    | Article 115 (third party observation)             |
| APP    | Cited by applicant                                 |
| APL    | Filed for appeal by applicant                      |
| FOP    | Filed for opposition by third party                |
| PRS    | Origin pre-grant/pre-search                         |
| ISR    | International Search Report                         |
| SEA    | Search Report                                      |
| SUP    | Supplementary Search Report                         |
| CH2    | PCT Chapter 2 (preliminary exam)                   |
| EXA    | Examination phase                                   |
| OPP    | Opposition phase (B2 publications only)            |
| TPO    | Third party observation                             |
| UNKNOWN| Unknown source                                     |

---

### Rejection Codes (US Applications)

| Code | Description                          | Example               |
|-------|------------------------------------|-----------------------|
| 101   | Subject matter eligibility         | `USREJ=("101")`       |
| 102   | Novelty                            | `USREJ=(US102)`       |
| 103   | Obviousness                       | `USREJ=("102" or "103")` |
| 112   | Specification inadequacy or indefiniteness | `USREJ=("112")`       |
| DP    | Non-statutory double patenting    | `USREJ=(DP)`          |

---

### FDA Search

| Field   | Code  | Example                   |
|---------|--------|---------------------------|
| FDA Data| FDA    | `FDA=(yes)`              |
|         |        | `FDA=(Colchicine)`       |
|         |        | `FDA=("204153")`         |

---

### SEP Search (Standard Essential Patents)

| Field | Code    | Example                    |
|-------|---------|----------------------------|
| SEP Data | SEP   | `SEP=(yes)`               |
|         |        | `SEP=(ETSI)`              |
|         | SEPPROJ | `SEPPROJ=(5G)`           |
|         | SEPSTD  | `SEPSTD=(TS"36")`        |
|         | SEPREF  | `SEPREF=("ISLD-202007-002")` |

---

### Patent Status Search

| Status                  | Code                      |
|-------------------------|---------------------------|
| Granted                 | `patentstatus=(granted)`  |
| Pending                 | `patentstatus=(pending)`  |
| Withdrawn               | `patentstatus=(withdrawn)`|
| Abandoned               | `patentstatus=(abandoned)`|
| Ceased                  | `patentstatus=(ceased)`   |
| Active                  | `patentstatus=(active)`   |
| Active - Reinstated     | `patentstatus=(active - reinstated)` |
| Expired - Lifetime      | `patentstatus=(expired - lifetime)`  |
| Expired - Fee related   | `patentstatus=(expired - fee related)`|
| Expired                 | `patentstatus=(expired)`  |
| Withdrawn - After Issue | `patentstatus=(withdrawn - afterissue)`|
| Revoked                 | `patentstatus=(revoked)`  |
| In-force (designated states only)   | `patentstatus=(in-force)`     |
| Not-in-force (designated states only) | `patentstatus=(not-in-force)` |

*Note: Patent status is indicative only; consult an attorney for authoritative status.*

---
### Legal Status Search

The patent status is the latest recorded status of a patent, indicating whether the application is pending, granted, or inactive. Note that patent status is a useful indicator but should not be considered authoritative. Always consult an attorney for authoritative expiration and status determinations.

#### Patent Status Field Search Codes

| Status                    | Search Code                       |
|---------------------------|---------------------------------|
| Granted                   | `patentstatus=(granted)`        |
| Pending                   | `patentstatus=(pending)`        |
| Withdrawn                 | `patentstatus=(withdrawn)`      |
| Abandoned                 | `patentstatus=(abandoned)`      |
| Ceased                    | `patentstatus=(ceased)`         |
| Active                    | `patentstatus=(active)`         |
| Active - Reinstated       | `patentstatus=(active - reinstated)` |
| Expired - Lifetime        | `patentstatus=(expired - lifetime)` |
| Expired - Fee related     | `patentstatus=(expired - fee related)` |
| Expired                   | `patentstatus=(expired)`        |
| Withdrawn - After Issue   | `patentstatus=(withdrawn - afterissue)` |
| Revoked                   | `patentstatus=(revoked)`        |
| In-force (designated states only)    | `patentstatus=(in-force)`   |
| Not-in-force (designated states only) | `patentstatus=(not-in-force)` |

---

### Legal Status Field

#### Search Codes and Examples

| Field           | Search Code                  | Example                              |
|-----------------|------------------------------|------------------------------------|
| Granted         | `GRANT=(yes)`                | `GRANT=(yes)`                      |
| Granted with country restriction | `GRANT=(CC)`        | `GRANT=(JP)`                      |
| Alive           | `ALIVE=(yes)`                | `ALIVE=(yes)`                      |
| Alive with country restriction | `ALIVE=(CC)`          | `ALIVE=(JP OR WO)`                |
| Dead            | `DEAD=(yes)`                 | `DEAD=(yes)`                      |
| Dead with country restriction | `DEAD=(CC)`            | `DEAD=(FR OR GB OR CA)`           |

---

### Legal Event Codes

High-level legal event categories can be searched using the `PRSC` field. When including the date, the format is a 4-digit year, optionally followed by a 2-digit month and 2-digit day (YYYY, YYYYMM, or YYYYMMDD).

| Field           | Search Code Format                 | Example                                  |
|-----------------|----------------------------------|------------------------------------------|
| Legal Event Code | `PRSC=(category)`                 | `PRSC=(H)`                              |
| With country    | `PRSC=(CC_category)`              | `PRSC=(EP_H)`                          |
| With country and date | `PRSC=(CC_category/date)`      | `PRSC=(EP_H/202011)`                   |
| With country and date range | `PRSC=(CC_category/date:date)` | `PRSC=(EP_H/20201115:20201215)`    |

---

### Legal Event Categories

| Code | Description                                  |
|-------|----------------------------------------------|
| A     | Application filing                          |
| B     | Application discontinuation                 |
| C     | Application revival                         |
| D     | Search and examination                      |
| E     | Pre-grant review request                    |
| F     | IP right grant                             |
| G     | Protection beyond IP right term             |
| H     | IP right cessation                         |
| K     | IP right revival                           |
| L     | IP right review request                     |
| M     | IP right maintenance                       |
| P     | Re-publication of document after modification |
| Q     | Document publication                        |
| R     | Party data change                          |
| S     | Information on licensing and similar transactions |
| T     | Administrative procedure adjustment        |
| U     | Payment                                    |
| V     | Appeal                                     |
| W     | Other                                      |
| Y     | Correction and deletion of event information |
| Z     | Classification pending                     |

---

### Litigation Search

**Litigation Field Search Code:**

- `LIT`  
- Example: `LIT=(yes)` — Find patents containing litigation data.

---

### Family Search

Use family commands to retrieve results on a family level. Including `E` in front of the `FAM` commands expands the search to extended families.

| Family Field               | Code        | Example                      | Description                             |
|----------------------------|-------------|------------------------------|---------------------------------------|
| Family search              | FAM         | `FAM=(TAC=(crane))`           | Retrieves all family members          |
| Families with specific countries | FAM_CC    | `FAM_CC=(EP and DE)`          | Families containing specific countries|
| Families with earliest publication date | FAM_EPD | `FAM_EPD>=2015`               | Earliest publication date meets search date |
| Families with latest publication date   | FAM_LPD  | `FAM_LPD=(202301)`            | Latest publication date meets search date   |
| Families with earliest priority date    | FAM_EPRD | `FAM_EPRD=(20200101)`         | Earliest priority date meets search date    |
| Families with specific earliest priority countries | FAM_EPRCC | `FAM_EPRCC=(US)`          | Families with specific earliest priority countries |
| Families with a specific number of applications | FAM_NA   | `FAM_NA>1`                    | Number of applications in family             |
| Families with a specific number of publications | FAM_NP   | `FAM_NP>=2`                   | Number of publications in family              |
| Families with a specific number of countries  | FAM_NC   | `FAM_NC=4`                    | Number of countries in family                  |

---

### Update Commands

Search when a record was added to the Minesoft Origin database using the `UE` command. `UE` can be queried using `NOW` or `YYWW`, where `YY` is the year and `WW` is the ISO week.

- `UE=NOW` — Find records added in the current week.  
- `UE=YYWW` — Find records added in a given week, e.g., `UE=2301` for the first week of 2023.  
- `UE=(YYWW:YYWW)` — Find records added in a week range, e.g., `UE=(2301:2304)` for first 4 weeks of 2023.

---