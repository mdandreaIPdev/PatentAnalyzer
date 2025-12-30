Minesoft Extract Data Dictionary:

Contents
Moderna Origin extract data dictionary: ................................................................................................ 1

BIBLIOGRAPHIC FIELDS ....................................................................................................................... 1

CITATION FIELDS ................................................................................................................................. 3

FAMILY DATA FIELDS .......................................................................................................................... 4

CLASSIFICATION FIELDS ...................................................................................................................... 5

LEGAL FIELDS ...................................................................................................................................... 7

PUBLICATION DATA: ........................................................................................................................... 9

ID: The ApplicaLon number for the searched document

BIBLIOGRAPHIC FIELDS
1.
2.  SimpleFamily: The ID for the simple family that the searched document
3.  ExtendedFamily: The ID for the extended family that the searched document belongs to
4.  GrantUCid: Patent number of the grant related to the applicaLon (this will oUen be idenLcal to

the ID)
IndexDate: The date this record was last indexed within Origin

5.
6.  Country: The Country code of the country where the searched patent document was

ﬁled/published.

7.  PublicaLonnumber: The publicaLon number for the searched document
8.  Kindcode: The Kind code/document type for the searched document

Available Kind codes are:
•  A – Patent
•  U – ULlity
•  P – Provisional applicaLon
•  W – PCT
•  F –Design
•  T –TranslaLon

9.  PublicaLondate: The publicaLon date of the searched document
10. Docdbfamilyid: the id number for the family
11. EnLtystatus: US speciﬁc ﬁeld assignee status with respect to organizaLon size as determined by

USPTO
Available enLty statuses are:

•  Undiscounted
•  Small
•  Micro

12. ApplicaLon number: ApplicaLon number for the searched patent
13. Original applicaLon number: The applicaLon number exactly as wriaen on the original patent

pdf on applicaLon

14. ApplicaLondate: The applicaLon date for the searched patent
15. PctapplicaLon: Patent Co-operaLon treaty (WO/WIPO) patent number




16. PrioriLes: An array containing priority marked against the searched patent
17. Applicants: An array comprising the name(s) of the enLty or person(s) that applied for the patent

Applicant array ﬁelds –
1.  Name: The name of the company or individual
2.  Source: The source of the data (EPO, Docdb, Peds feed etc)

Available sources are:

•  Patent-oﬃce – IdenLﬁes documents published by PTO’s and documents from 3rd

party providers that receive data from naLonal patent oﬃces

•  Docdb – Weekly updates from the EPO Docdb service
•  Google – English translaLons via google’s translaLon service
•  Translated – Human translated content
•  Mxw-smt –Data translated by staLsLcal machine translaLon
•  Us-assign – Reassignment data from the USPTO
•
•
•

Inpadoc-Is – Legal status events from the EPO INPADOC service
Ipcr and mcf – reclassiﬁcaLon ﬁles from EPO and USPTO respecLvely
Iﬁ – value added data from IFI claims

3.  Type: Deﬁnes the type of applicant – us only ﬁeld

Values include:
01= Unassigned
02= US company or corporaLon
03= Non-US company or corporaLon
04= US individual
05= Non – US individual
08= US county government
09= US state government

4.  Address: Contains any address informaLon held for the applicant – city, country, street etc.
5.  Variants: Contains variaLons of the name of the parent enLty or individual if this name
appears wriaen diﬀerently within the family or other patents within the database.

18. Assignees: An array comprising the name(s) of the enLty of person(s) that have owned the

patent

19. Assignee array ﬁelds – See applicant
20. UlLmateowner: The current owner of the patent taking into account reassignment events
21. Inventors: An array comprising the name(s) of the inventor(s) of the patent
22. Inventor array ﬁelds – see applicant
23. Agents: An array comprising the name(s) of the agents that ﬁled the patent
24. Agent array ﬁelds – see applicant
25. Examiners: An array comprising the name(s) of the examiners that ﬁled the patent
26. Examiner array ﬁelds – as applicant with one addiLon:

1.  Examiner-level: The level of the examiner (USPTO only, junior or primary)

27. Drawings: An array comprising the ﬁelds related to the drawings appended to the patent

Drawings array fields –

1.  Num: An integer showing the order in which the drawings are arranged in the original patent
2.  File: The ﬁlename for the drawing
3.  Width: How many mm wide is the original drawing
4.  Height: How many mm high is the original drawing




5.  Content: What kind of content the ﬁle is – this will always be “drawing”
6.  Format: The ﬁle format for the drawing
7.  OrientaLon: Is the drawing landscape or portrait? Portrait by default.
8.

Inline: Is the drawing the inline drawing

28. Grant: A true/false ﬁeld to determine whether the document is granted

CITATION FIELDS
Forwardcitations: An array comprising the patents marked as forwards citations on the searched
patent

Forwardcitations array fields –

1.  An: The forward citaLon applicaLon number
2.  Ucid: The Patent number of the forwards citaLon
3.  Categories: The citaLon category code e.g. X for novelty (only applicable if added by the

examiner)

4.  Load sources: The source of the citaLon data
5.  Origin-codes: The origin code for the source – SEA for search report, Ex for examiner etc
6.  Created by NPL: Was the citaLon added as a result of Non-patent literature (e.g. arLcles)

found during the search report

Backwardcitations: An array comprising the patents marked as backwards citations on the searched
patent

Backwards citations fields –

1.  Ucid: The Patent number of the backwards citaLon
2.  Text: The descripLon of the citaLon if applicable
3.  Date: Date citaLon added by examiner (if null, citaLon was provided by applicant in search

report)

4.  Load sources: The source of the citaLon data
5.  Origin-codes: The origin code for the source – SEA for search report, Ex for examiner etc.
6.  Categories: The citaLon category code e.g. X for novelty (only applicable if added by the

examiner)

7.  Created by NPL: Was the citaLon added as a result of Non-patent literature (e.g. arLcles)

found during the search report

8.  Non-patent literature: An array comprising the non-patent literature citaLons on the

searched patent family

Non-patent literature fields -

1.  Text: The Ltle of the document or arLcle
2.  Load-sources: the source of the citaLon data
3.  Origin-codes: The origin code for the source – SEA for search report, Ex for examiner etc.
4.  Categories: The citaLon category code e.g. X for novelty (only applicable if added by the

examiner)

5.  Type: The type of citaLon document (book, arLcle, online etc)

FAMILY DATA FIELDS

1.  Grantudic:The unique patent number for the family representaLve grant (if any)
2.  Simplefamily: The patent number whose priority code(s) are shared by other members of the

family to form a simple family

3.  Extendedfamily: The patent number whose priority code(s)  are shared by other members of

the family to form an extended family

4.  Familydata: An array comprising the family informaLon on other publicaLons and documents

within the simple and extended families of the searched patent

a.  Family data array ﬁelds – simple family data

5.  Simplefamilyid: The patent number whose priority code(s) are shared by other members of

the family to form a simple family

6.  Extended-family-id: : The patent number whose priority code(s)  are shared by other

members of the family to form an extended family

7.  Simple family data: An array comprising the informaLon relaLng to the simple family
8.  PublicaLons: An array detailing the publicaLons within the simple family

PublicaLon array ﬁelds -
1.  Ad: ApplicaLon date
2.  An: ApplicaLon number
3.  Pd: PublicaLon date
4.  Ucid: the publicaLon number where applicable
5.  created-load-id: the load number determining when this record was ﬁrst loaded to the

database

9.  Earliest prioriLes: An array comprising the earliest priority and associated applicaLon

number for the simple family
Earliest prioriLes ﬁelds -
1.  Ad: The earliest applicaLon date in the simple family
2.  An: The applicaLon number associated with the earliest applicaLon date

Family data array fields – extended family data

1.  Simplefamilyid: The patent number whose priority code(s) are shared by other members

of the family to form a simple family

2.  Extended-family-id: : The patent number whose priority code(s)  are shared by other

members of the family to form an extended family

3.  extended family data: An array comprising the informaLon relaLng to the extended

family

4.  PublicaLons: An array detailing the publicaLons within the simple family

PublicaLons array ﬁelds -

1.  Ad: ApplicaLon date
2.  An: ApplicaLon number
3.  Pd: PublicaLon date
4.  Ucid: the publicaLon number where applicable
5.  created-load-id: the load number determining when this record was ﬁrst loaded to the

database

6.  Earliest prioriLes: An array comprising the earliest priority and associated applicaLon

number for the simple family

Earliest priorities fields -

1.  Ad: The earliest applicaLon date in the simple family
2.  An: The applicaLon number associated with the earliest applicaLon date

CLASSIFICATION FIELDS
Classifications: An array comprising the classification codes associated with the searched patent

These are broken down into separate arrays for IPC, CPC, ECLA, Locarno, USPC, JP F-index and JP F-
terms.

IPC array fields –

1.  Code: The IPC code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.
InvenLon: Does the code relate to the invenLon or is the code addiLonal
4.  Sources – an array comprising informaLon related to the source of the code being added to

the patent
Sources array ﬁelds –

1.  Version: The Version of the code applied
2.  Level: The level of the classiﬁcaLon code applied (Main, Subclass, subgroup, secLon etc)
3.  Main: True false ﬁeld denoLng whether this code is the main class code for this patent

document
InvenLon: Does the code relate to the invenLon or is the code addiLonal

4.
5.  Date:  Date the code was added
6.  Status: The status of the applied classiﬁcaLon code – original or reclassiﬁed.
7.  Source: The data source for this class code – human, machine generated
8.  Oﬃce: The CC code of the patent oﬃce applying the classiﬁcaLon
9.  Load-source: The source of the classiﬁcaLon data loaded into the database e.g. Docdb

CPC Array fields –

1.  Code: The CPC code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.
InvenLon: Does the code relate to the invenLon or is the code addiLonal
4.  Sources – an array comprising informaLon related to the source of the code being added to

the patent
Sources array ﬁelds –

1.  Version: The Version of the code applied
2.  Level: The level of the classiﬁcaLon code applied (Main, Subclass, subgroup, secLon etc)
3.  Main: True false ﬁeld denoLng whether this code is the main class code for this patent document
InvenLon: Does the code relate to the invenLon or is the code addiLonal

4.
5.  Date:  Date the code was added
6.  Status: The status of the applied classiﬁcaLon code – original or reclassiﬁed.
7.  Source:  The data source for this class code – human, machine generated
8.  Oﬃce: The CC code of the patent oﬃce applying the classiﬁcaLon
9.  Load-source: The source of the classiﬁcaLon data loaded into the database e.g. Docdb

Locarno array fields –

1.  Code: The Locarno code applied
2.  Main: determines whether the classiﬁcaLon code is the main code for the document
3.  Sources: an array comprising informaLon related to the source of the Locarno code and the

scheme applied.
Source array ﬁelds -

1.  Main: determines whether this source is the primary source for this data
2.  Load source: The source of the classiﬁcaLon data loaded into the database e.g. Docdb

ECLA array fields -

1.  Code: The Locarno code applied
2.  Sources: an array comprising informaLon related to the source of the Locarno code and the scheme applied.

Source array ﬁelds -

3.  Scheme: Indicates when the ECLA code is based on the European ClassiﬁcaLon System (EC)
or is an internal EPO classiﬁcaLon (ICO=In Computer Only). Other scheme values are IDT
(Indeling der Techniek), an old Dutch Patent ClassiﬁcaLon scheme, and ECNO, which
indicates ECLA symbols that have been allocated to a document by a patent examiner who
does not work for the EPO

4.  Load-source: The source of the classiﬁcaLon data loaded into the database e.g. Docdb

USPC array fields -

1.  Code: The US class code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.  Sources: an array comprising informaLon related to the source of the Locarno code and the

scheme applied.
Source array ﬁelds –

1.  Main: determines whether this source is the primary source for this data
2.  Load-source: The source of the classiﬁcaLon data loaded into the database e.g. Docdb

Japanese F-Index array fields –

1.  Code: The F-Index code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.  Sources: an array comprising informaLon related to the source of the Locarno code and the

scheme applied.
Source array ﬁelds –

1.  Main: determines whether this source is the primary source for this data
2.  Load-source: The source of the classiﬁcaLon data loaded into the database e.g. Docdb

Japanese F-Term array fields -

1.  Code: The F-Term code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.  Sources: an array comprising informaLon related to the source of the Locarno code and the

scheme applied.
Source array ﬁelds –

4.  Load-source: The source of the classiﬁcaLon data loaded into the database e.g. Docdb

LEGAL FIELDS
Legalstatuses: An array comprising the legal events captured against the searched patent. These
fields are sometimes prefaced with an attributes array

1.  Aaributes: An array comprising aaributes of a legal event such as dates, parLes, free format

text etc

2.  Type: The type of aaribute (eﬀecLve date, free text, names etc)
3.  Value: The value related to the type, eg. The eﬀecLve date, the name of a company, the

patent oﬃce decision reason etc
Legal status array ﬁelds –

1.  Title: The Ltle of the legal event – this is oUen a short descripLon of the event e.g.

“Maintenance fee reminder mailed”

2.  Code: The Event code
3.  Country: The Country code for the jurisdicLon in which the event occurred
4.  Date: The date of the event
5.

Impact: Was the event negaLve or posiLve regarding the conLnued protecLon for this
invenLon?

6.  Category: The code for the event group this event falls within
7.  Source: The source of this legal event.

Patentstatuses: An array comprising information related to the dead/alive status of the patent
across its jurisdictions, estimating its expected expiry, and stating any reasons for early expiry if the
patent has lapsed, been withdrawn or abandoned. Jurisdictions are returned in an array of their CC
codes.

1.  Unadjustedexpirydate: This date takes the ﬁling date of the patent and adds 20 years to it to

get a simple predicted expiry date

2.  Adjustedexpirydate: This date takes the above date and applies any patent term adjustment

events, conLnuaLons etc to reevaluate the lifeLme of the patent

3.  Expectedexpirydate:If the patent is sLll in force, this ield holds the esLmated expiry date

taking into account term adjustments etc. If the patent has already expired for any reason,
this ﬁeld will list the expiry date.

4.  ExpectedexpiryexplanaLon: This array comprises ﬁelds detailing the decision made in

“expected expiry date” and breaks down how the calculaLon was made if the patent is sLll
alive. If the patent is dead, the event that caused this will be listed in the ﬁnal ﬁeld.

Expected Expiry ExpanaLon ﬁelds -

1.  Expiry-date: The expiraLon date for this patent – if in the future when the patent is

sLll in force, this is the expected expiraLon date

2.  Ref-date: Date of public noLﬁcaLon
3.  Ref-an: The originaLng applicaLon number for this patent
4.  Pta-days: The number of patent term adjustment days
5.  Pte: Has a Patent term extension been applied True/false
6.  Td: Is a terminal disclaimer present on this publicaLon True/false
7.  Termlength-years: an integer staLng the number of years this patent is expected to

be in force from ﬁling

8.  ExplanaLon: An explanaLon as to why this term length was applied
9.  ExplanaLon link: A link to the patent term legislaLon/regulaLon of the appropriate

PTO

10. Early-expiry-date: The date of the early expiraLon
11. Early-expiry-event: The event that caused the early expiraLon

5.  Hasterminaldisclaimer: Does the patent have a terminal disclaimer True/false ﬁeld
6.  Hasregulatoryextension: Has a regulatory extension been applied in this case True/false ﬁeld
7.  UsapplicaLonstatus: The currentstatus of the US applicaLon (e.g. grant)
8.  UsapplicaLonstatusdate: The date the preceding status took eﬀect (e.g. date of grant)
9.  Usartunit: The USPTO dept. code that granted the applicaLon
10. Usassignments: An array comprising the assignment/reassignment events recorded against

this document for change of ownership

Us assignments array ﬁelds –
1.  Reel-no: the reel number for a US assignment, combined with a frame number to

idenLfy the speciﬁc record locaLon, format NNNNNN

2.  Frame-no: the second part of the US Reel-frame number, format NNNN

11. Assignees: An array comprising the details of the new assignee(s)

Assignees array ﬁelds –

1.  City: City of correspondence address
2.  Name: non-standardised assignee name (as wriaen on document)
3.  Country: Country of correspondence address
4.  Postcode: Postcode of correspondence address
5.  Address-1: Line 1 of address
6.  Address-2: Line 2 of address
7.  Name-standardized: Standardized assignee name – normalised by MinesoU to

remove variaLons in naming convenLon to provide a standardised name that will
ﬁnd all variaLons of a single corporate enLty

12. Assignors: An array comprising the details of the assignors/previous assignee

Assignors array fields –

1.  Name: The name of the person(s) or enLty(ies) that are transferring the patent rights to

the assignees above in the response

2.  ExecuLon date: The date from which the assignment took eﬀect

13. Page-count: Number of pages detailing the reassignment in the feel-frame system
14. Correspondent: An array comprising the details of the agent overseeing the assignment
15. Recorded-date: The date the assignment was recorded – this is a single date for each unique

reel-frame number.

16. Conveyance-text: A descripLon of the type of assignment if available
17. Last-update-date: Date of the latest assignment event recorded against the currently viewed

document

PUBLICATION DATA:

Indexdate: The date this publicaLon was last indexed

1.
2.  Docdesc: A descripLon of the document type
3.  Design: True false ﬁeld determining if the patent is a design patent
4.  ULlitymodel: True false ﬁeld determining if the patent is a uLlity patent
5.  Plant: True false ﬁeld determining if the patent is a plant patent
6.  Type: Determines the type of document, e.g. patent
7. Ipctechnologysector: The technology sector associated with the ﬁrst main code e.g.
Mechanical engineering
8. Ipctechnologyﬁeld: The technology ﬁeld associated with the main IPC code e.g. Other special
machines
9.  Adjustedexpirydate: The patent expiry date taking into account extensions and adjustments
10. Expectedexpirydate: The expected expiraLon date for this patent – this ﬁeld either holds a date in the future for patents that are still in force, or the actual expiraLon date if the patent has already expired

11. Pending: True false ﬁeld determining if the patent has been granted or is pending
12. Drawings: count of drawings in the document
13. BackwardcitaLons: Count of backwards citaLons on the document
14. Nonpatentliterature: Count of Non-Patent-literature citaLons on the document
15. Chemicals: An array broken down by language showing the chemical enLLes found in the
text, data related to the enLLes and counts of their incidence in speciﬁc text areas.

Chemicals array fields -

1.  Title count: Count of occurrences of the chemical enLty in the Ltle
2.  Abstract count: Count of occurrences of the chemical enLty in the abstract
3.  DescripLon count: Count of occurrences of the chemical enLty in the DescripLon
4.  Smiles: “O”: the Smiles string from the chemical enLty
5.  Std_inchikey: The inchikey for the chemical enLty
6.  Names: An array comprising other names and terms for this chemical
7.
Images: A reference to any images showing this chemical enLty
8.  Rgrouptable entries: Any R-groups deﬁned within he patent containing this chemical

enLty

9.  Compound_number: Shows the compound number associated with this chemical if any

(US only)

10. Compound_properLes: An array recording the properLes of the chemical

enLty/compound

Compound property array ﬁelds –

1.  Type: The quanLty type used for this chemical enLty/compound
2.  Units : The unit of measurement (paired with the “value” ﬁeld)
3.  DescripLons :  A descripLon of the chemical
4.  Value: The measured value of the chemical (if any)
5.

IsacLvity: indicates if the type corresponds to biological acLvity data

16. Claims count: The number of claims in the document
17. Independentclaimscount: The number of independent claims
18. Firstclaims: the Full text of the ﬁrst claim
19. UlLmateowner: The owner of the patent taking reassignments into account
20. Score: The search score for the patent – in the publicaLon query this will always be “1”
21. Title: The full text Ltle of the searched patent
22. Claims: The full text claims of the searched patent. This will include markup notaLon
23. Abstracts: The full text abstract of the searched patent
24. DescripLon: The full text descripLon of the searched patent. This will include markup

notaLon

25. RelatedDocuments: An array comprising details of any records that share an application number with the searched patent

26. Rel: The type of document
27. Pub-original: The publicaLon number of the document
28. Pub-date: The publish date of the document

-note: where the text is drawn from a machine translation, “_mt” will be appended to the end of the
title, claims, abstract and description fields.
