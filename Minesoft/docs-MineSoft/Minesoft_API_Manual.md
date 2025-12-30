Contents

Minesoft Origin API Manual ................................................................................................................ 3

Origin API help page: ........................................................................................................................... 3

API Methods ........................................................................................................................................ 3

Publication call: ................................................................................................................................... 4

Post fields: ....................................................................................................................................... 4

Field list for Publication call query results ...................................................................................... 4

Bulkpublications call: ........................................................................................................................ 16

Call Fields: ..................................................................................................................................... 16

Call Example: ................................................................................................................................. 16

Response fields: ............................................................................................................................ 16

Query call: ......................................................................................................................................... 17

Call Fields: ..................................................................................................................................... 17

Call Example: ................................................................................................................................. 17

Response fields: ............................................................................................................................ 17

Response example: ....................................................................................................................... 18

Stats Call: ........................................................................................................................................... 19

Call fields: ...................................................................................................................................... 19

Call example: ................................................................................................................................. 19

Response fields: ............................................................................................................................ 19

Response example: ....................................................................................................................... 20

Lastmodified Call: .............................................................................................................................. 22

Call fields: ...................................................................................................................................... 22

Call example: ................................................................................................................................. 22

Response fields: ............................................................................................................................ 22

Queryupdate Call: ............................................................................................................................. 23

Call fields: ...................................................................................................................................... 23

Call Example: ................................................................................................................................. 23

Fields returned: ............................................................................................................................. 23

Response example: ....................................................................................................................... 23

Getlinks Call:...................................................................................................................................... 24

Call Fields: ..................................................................................................................................... 24

Call Example: ................................................................................................................................. 24

Fields Returned: ............................................................................................................................ 24

Response example: ....................................................................................................................... 24































Minesoft Origin API Manual
Api Version: V1.0

Origin API help page:
The Minesoft Origin API can be tested and accessed via our help page here:

https://origin-api.minesoft.com/v1/

The help page lists the available methods above, gives some information on how to use the fields
within each call and can generate example calls for the more complicated methods via a user friendly
form.

Calls can be tested and examples of the responses can also be viewed via this page.

Examples on how to integrate calls with CURL and Python are shown at the bottom of the page.

API Methods
There are 7 methods available using the Minesoft origin API.

These methods are explained in more detail in their own sections of the manual.

Available methods:

•  Publication: This call method retrieves the biblio and (if the option for biblio only is not set)

the full text fields for a single publication cited in the call.

•  Bulkpublication: This call method is identical to the publication method, but retrieves up to

100 publications at a time, defined as a list of publication ids in the call separated by
comma’s. The fields returned are the same as seen in the publication response, and are
arranged in a Publications array that fits around the response data.

•  Query: This call allows the user to mimic an origin search step including the sort and group

options, and will return a list of Patent numbers that can be inserted into other call methods
to retrieve additional data.

•  Stats: This call allows users to insert a query and up to two data dimensions to sort the

returned data, e.g. searching for a company portfolio arranged by publication country against
dead/alive status to retrieve a breakdown of the searched company portfolio broken down
by CC of filing and by dead/alive status. It is currently only possible to break down the
returned dataset by 2 dimensions. Upper limits for the number of buckets results can be
sorted into for each dimension can be set by the user.
Lastmodified: This call returns the LoadIDs for the most recent creation and modification
actions within the database – these IDs can be used to retrieve records that were created on
modified during these runs.

•

•  Queryupdate: This call returns the list of publications that have been created or modified

after the date entered in the method.

•  Getlinks: This call generates links to the FamilyTree and PDF records for the patent number

inserted into the method.





Publication call:
The publication call will fetch the data for a specific publication. The response can be set to
bibliographic fields only to remove the full text fields (claims and description) or this option can be
left unset to retrieve all available fields.

Post fields:
Required fields:

Id: Requires a valid Origin publication ID to retrieve – format = CC-PN-KD eg: US450000-A.

Optional fields:

Biblio: A yes/no field to determine whether the response should be limited to bibliographic fields
only or should also include the full text fields.

ID: The Application number for the searched document

Field list for Publication call query results
Bibliographic fields
1.
2.  SimpleFamily: The ID for the simple family that the searched document
3.  ExtendedFamily: The ID for the extended family that the searched document belongs to
4.  GrantUCid: Patent number of the grant related to the application (this will often be identical to

the ID)
IndexDate: The date this record was last indexed within Origin

5.
6.  Country: The Country code of the country where the searched patent document was

filed/published.

7.  Publicationnumber: The publication number for the searched document
8.  Kindcode: The Kind code/document type for the searched document

Available Kind codes are:
•  A – Patent
•  U – Utility
•  P – Provisional application
•  W – PCT
•  F –Design
•  T –Translation

9.  Publicationdate: The publication date of the searched document
10. Docdbfamilyid: the id number for the family
11. Entitystatus: US specific field assignee status with respect to organization size as determined by

USPTO
Available entity statuses are:

•  Undiscounted
•  Small
•  Micro

12. Application number: Application number for the searched patent
13. Original application number: The application number exactly as written on the original patent

pdf on application

14. Applicationdate: The application date for the searched patent



15. Pctapplication: Patent Co-operation treaty (WO/WIPO) patent number
16. Priorities: An array containing priority marked against the searched patent
17. Applicants: An array comprising the name(s) of the entity or person(s) that applied for the patent

Applicant array fields –
1.  Name: The name of the company or individual
2.  Source: The source of the data (EPO, Docdb, Peds feed etc)

Available sources are:

•  Patent-office – Identifies documents published by PTO’s and documents from 3rd

party providers that receive data from national patent offices

•  Docdb – Weekly updates from the EPO Docdb service
•  Google – English translations via google’s translation service
•  Translated – Human translated content
•  Mxw-smt –Data translated by statistical machine translation
•  Us-assign – Reassignment data from the USPTO
•
•
•

Inpadoc-Is – Legal status events from the EPO INPADOC service
Ipcr and mcf – reclassification files from EPO and USPTO respectively
Ifi – value added data from IFI claims

3.  Type: Defines the type of applicant – us only field

Values include:
01= Unassigned
02= US company or corporation
03= Non-US company or corporation
04= US individual
05= Non – US individual
08= US county government
09= US state government

4.  Address: Contains any address information held for the applicant – city, country, street etc.
5.  Variants: Contains variations of the name of the parent entity or individual if this name
appears written differently within the family or other patents within the database.

18. Assignees: An array comprising the name(s) of the entity of person(s) that have owned the

patent

19. Assignee array fields – See applicant
20. Ultimateowner: The current owner of the patent taking into account reassignment events
21. Inventors: An array comprising the name(s) of the inventor(s) of the patent
22. Inventor array fields – see applicant
23. Agents: An array comprising the name(s) of the agents that filed the patent
24. Agent array fields – see applicant
25. Examiners: An array comprising the name(s) of the examiners that filed the patent
26. Examiner array fields – as applicant with one addition:

1.  Examiner-level: The level of the examiner (USPTO only, junior or primary)

27. Drawings: An array comprising the fields related to the drawings appended to the patent





Drawings array fields –

1.  Num: An integer showing the order in which the drawings are arranged in the original patent
2.  File: The filename for the drawing
3.  Width: How many mm wide is the original drawing
4.  Height: How many mm high is the original drawing
5.  Content: What kind of content the file is – this will always be “drawing”
6.  Format: The file format for the drawing
7.  Orientation: Is the drawing landscape or portrait? Portrait by default.
8.

Inline: Is the drawing the inline drawing

28. Grant: A true/false field to determine whether the document is granted



































Citation fields
Forwardcitations: An array comprising the patents marked as forwards citations on the searched
patent

Forwardcitations array fields –

1.  An: The forward citation application number
2.  Ucid: The Patent number of the forwards citation
3.  Categories: The citation category code e.g. X for novelty (only applicable if added by the

examiner)

4.  Load sources: The source of the citation data
5.  Origin-codes: The origin code for the source – SEA for search report, Ex for examiner etc
6.  Created by NPL: Was the citation added as a result of Non-patent literature (e.g. articles)

found during the search report

Backwardcitations: An array comprising the patents marked as backwards citations on the searched
patent

Backwards citations fields –

1.  Ucid: The Patent number of the backwards citation
2.  Text: The description of the citation if applicable
3.  Date: Date citation added by examiner (if null, citation was provided by applicant in search

report)

4.  Load sources: The source of the citation data
5.  Origin-codes: The origin code for the source – SEA for search report, Ex for examiner etc.
6.  Categories: The citation category code e.g. X for novelty (only applicable if added by the

examiner)

7.  Created by NPL: Was the citation added as a result of Non-patent literature (e.g. articles)

found during the search report

8.  Non-patent literature: An array comprising the non-patent literature citations on the

searched patent family

Non-patent literature fields -

1.  Text: The title of the document or article
2.  Load-sources: the source of the citation data
3.  Origin-codes: The origin code for the source – SEA for search report, Ex for examiner etc.
4.  Categories: The citation category code e.g. X for novelty (only applicable if added by the

examiner)

5.  Type: The type of citation document (book, article, online etc)







Family data fields

1.  Grantudic:The unique patent number for the family representative grant (if any)
2.  Simplefamily: The patent number whose priority code(s) are shared by other members of the

family to form a simple family

3.  Extendedfamily: The patent number whose priority code(s)  are shared by other members of

the family to form an extended family

4.  Familydata: An array comprising the family information on other publications and documents

within the simple and extended families of the searched patent

a.  Family data array fields – simple family data

5.  Simplefamilyid: The patent number whose priority code(s) are shared by other members of

the family to form a simple family

6.  Extended-family-id: : The patent number whose priority code(s)  are shared by other

members of the family to form an extended family

7.  Simple family data: An array comprising the information relating to the simple family
8.  Publications: An array detailing the publications within the simple family

Publication array fields -
1.  Ad: Application date
2.  An: Application number
3.  Pd: Publication date
4.  Ucid: the publication number where applicable
5.  created-load-id: the load number determining when this record was first loaded to the

database

9.  Earliest priorities: An array comprising the earliest priority and associated application

number for the simple family
Earliest priorities fields -
1.  Ad: The earliest application date in the simple family
2.  An: The application number associated with the earliest application date

Family data array fields – extended family data

1.  Simplefamilyid: The patent number whose priority code(s) are shared by other members of

the family to form a simple family

2.  Extended-family-id: : The patent number whose priority code(s)  are shared by other

members of the family to form an extended family

3.  extended family data: An array comprising the information relating to the extended family

4.  Publications: An array detailing the publications within the simple family

Publications array fields -

6.  Ad: Application date
7.  An: Application number
8.  Pd: Publication date
9.  Ucid: the publication number where applicable
10. created-load-id: the load number determining when this record was first loaded to the

database

11. Earliest priorities: An array comprising the earliest priority and associated application

number for the simple family



Earliest priorities fields -

3.  Ad: The earliest application date in the simple family
4.  An: The application number associated with the earliest application date





























Classification fields
Classifications: An array comprising the classification codes associated with the searched patent

These are broken down into separate arrays for IPC, CPC, ECLA, Locarno, USPC, JP F-index and JP F-
terms.

IPC array fields –

1.  Code: The IPC code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.
Invention: Does the code relate to the invention or is the code additional
4.  Sources – an array comprising information related to the source of the code being added to

the patent
Sources array fields –

1.  Version: The Version of the code applied
2.  Level: The level of the classification code applied (Main, Subclass, subgroup, section etc)
3.  Main: True false field denoting whether this code is the main class code for this patent

document
Invention: Does the code relate to the invention or is the code additional

4.
5.  Date:  Date the code was added
6.  Status: The status of the applied classification code – original or reclassified.
7.  Source: The data source for this class code – human, machine generated
8.  Office: The CC code of the patent office applying the classification
9.  Load-source: The source of the classification data loaded into the database e.g. Docdb

CPC Array fields –

1.  Code: The CPC code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.
Invention: Does the code relate to the invention or is the code additional
4.  Sources – an array comprising information related to the source of the code being added to

the patent
Sources array fields –

1.  Version: The Version of the code applied
2.  Level: The level of the classification code applied (Main, Subclass, subgroup, section etc)
3.  Main: True false field denoting whether this code is the main class code for this patent

document
Invention: Does the code relate to the invention or is the code additional

4.
5.  Date:  Date the code was added
6.  Status: The status of the applied classification code – original or reclassified.
7.  Source:  The data source for this class code – human, machine generated
8.  Office: The CC code of the patent office applying the classification
9.  Load-source: The source of the classification data loaded into the database e.g. Docdb





Locarno array fields –

1.  Code: The Locarno code applied
2.  Main: determines whether the classification code is the main code for the document
3.  Sources: an array comprising information related to the source of the Locarno code and the

scheme applied.
Source array fields -

1.  Main: determines whether this source is the primary source for this data
2.  Load source: The source of the classification data loaded into the database e.g. Docdb

ECLA array fields -

1.  Code: The ECLA code applied
2.  Sources: an array comprising information related to the source of the ECLA code and the

scheme applied.
Source array fields -

3.  Scheme: Indicates when the ECLA code is based on the European Classification System (EC)
or is an internal EPO classification (ICO=In Computer Only). Other scheme values are IDT
(Indeling der Techniek), an old Dutch Patent Classification scheme, and ECNO, which
indicates ECLA symbols that have been allocated to a document by a patent examiner who
does not work for the EPO

4.  Load-source: The source of the classification data loaded into the database e.g. Docdb

USPC array fields -

1.  Code: The US class code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.  Sources: an array comprising information related to the source of the US class code and the

scheme applied.
Source array fields –

1.  Main: determines whether this source is the primary source for this data
2.  Load-source: The source of the classification data loaded into the database e.g. Docdb

Japanese F-Index array fields –

1.  Code: The F-Index code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.  Sources: an array comprising information related to the source of the F-Index code and the

scheme applied.
Source array fields –

1.  Main: determines whether this source is the primary source for this data
2.  Load-source: The source of the classification data loaded into the database e.g. Docdb

Japanese F-Term array fields -

1.  Code: The F-Term code applied
2.  Main: Is the code the main code associated with this patent (true/false)
3.  Sources: an array comprising information related to the source of the F-Term code and the

scheme applied.
Source array fields –

4.  Load-source: The source of the classification data loaded into the database e.g. Docdb

Legal fields
Legalstatuses: An array comprising the legal events captured against the searched patent. These
fields are sometimes prefaced with an attributes array

1.  Attributes: An array comprising attributes of a legal event such as dates, parties, free format

text etc

2.  Type: The type of attribute (effective date, free text, names etc)
3.  Value: The value related to the type, eg. The effective date, the name of a company, the

patent office decision reason etc
Legal status array fields –

1.  Title: The title of the legal event – this is often a short description of the event e.g.

“Maintenance fee reminder mailed”

2.  Code: The Event code
3.  Country: The Country code for the jurisdiction in which the event occurred
4.  Date: The date of the event
5.

Impact: Was the event negative or positive regarding the continued protection for this
invention?

6.  Category: The code for the event group this event falls within
7.  Source: The source of this legal event.

Patentstatuses: An array comprising information related to the dead/alive status of the patent across
its jurisdictions, estimating its expected expiry, and stating any reasons for early expiry if the patent
has lapsed, been withdrawn or abandoned. Jurisdictions are returned in an array of their CC codes.

1.  Unadjustedexpirydate: This date takes the filing date of the patent and adds 20 years to it to

get a simple predicted expiry date

2.  Adjustedexpirydate: This date takes the above date and applies any patent term adjustment

events, continuations etc to reevaluate the lifetime of the patent

3.  Expectedexpirydate:If the patent is still in force, this ield holds the estimated expiry date

taking into account term adjustments etc. If the patent has already expired for any reason,
this field will list the expiry date.

4.  Expectedexpiryexplanation: This array comprises fields detailing the decision made in

“expected expiry date” and breaks down how the calculation was made if the patent is still
alive. If the patent is dead, the event that caused this will be listed in the final field.

Expected Expiry Expanation fields -

1.  Expiry-date: The expiration date for this patent – if in the future when the patent is

still in force, this is the expected expiration date

2.  Ref-date: Date of public notification
3.  Ref-an: The originating application number for this patent
4.  Pta-days: The number of patent term adjustment days
5.  Pte: Has a Patent term extension been applied True/false
6.  Td: Is a terminal disclaimer present on this publication True/false
7.  Termlength-years: an integer stating the number of years this patent is expected to

be in force from filing

8.  Explanation: An explanation as to why this term length was applied
9.  Explanation link: A link to the patent term legislation/regulation of the appropriate

PTO

10. Early-expiry-date: The date of the early expiration


11. Early-expiry-event: The event that caused the early expiration

5.  Hasterminaldisclaimer: Does the patent have a terminal disclaimer True/false field
6.  Hasregulatoryextension: Has a regulatory extension been applied in this case True/false field
7.  Usapplicationstatus: The currentstatus of the US application (e.g. grant)
8.  Usapplicationstatusdate: The date the preceding status took effect (e.g. date of grant)
9.  Usartunit: The USPTO dept. code that granted the application
10. Usassignments: An array comprising the assignment/reassignment events recorded against

this document for change of ownership

Us assignments array fields –
1.  Reel-no: the reel number for a US assignment, combined with a frame number to

identify the specific record location, format NNNNNN

2.  Frame-no: the second part of the US Reel-frame number, format NNNN

11. Assignees: An array comprising the details of the new assignee(s)

Assignees array fields –

1.  City: City of correspondence address
2.  Name: non-standardised assignee name (as written on document)
3.  Country: Country of correspondence address
4.  Postcode: Postcode of correspondence address
5.  Address-1: Line 1 of address
6.  Address-2: Line 2 of address
7.  Name-standardized: Standardized assignee name – normalised by Minesoft to

remove variations in naming convention to provide a standardised name that will
find all variations of a single corporate entity

12. Assignors: An array comprising the details of the assignors/previous assignee

Assignors array fields –

1.  Name: The name of the person(s) or entity(ies) that are transferring the patent rights to

the assignees above in the response

2.  Execution date: The date from which the assignment took effect

13. Page-count: Number of pages detailing the reassignment in the feel-frame system
14. Correspondent: An array comprising the details of the agent overseeing the assignment
15. Recorded-date: The date the assignment was recorded – this is a single date for each unique

reel-frame number.

16. Conveyance-text: A description of the type of assignment if available
17. Last-update-date: Date of the latest assignment event recorded against the currently viewed

document











Publication data:

Indexdate: The date this publication was last indexed

1.
2.  Docdesc: A description of the document type
3.  Design: True false field determining if the patent is a design patent
4.  Utilitymodel: True false field determining if the patent is a utility patent
5.  Plant: True false field determining if the patent is a plant patent
6.  Type: Determines the type of document, e.g. patent
7.

Ipctechnologysector: The technology sector associated with the first main code e.g.
Mechanical engineering
Ipctechnologyfield: The technology field associated with the main IPC code e.g. Other special
machines

8.

9.  Adjustedexpirydate: The patent expiry date taking into account extensions and adjustments
10. Expectedexpirydate: The expected expiration date for this patent – this field either holds a

date in the future for patents that are still in force, or the actual expiration date if the patent
has already expired

11. Pending: True false field determining if the patent has been granted or is pending
12. Drawings: count of drawings in the document
13. Backwardcitations: Count of backwards citations on the document
14. Nonpatentliterature: Count of Non-Patent-literature citations on the document
15. Chemicals: An array broken down by language showing the chemical entities found in the
text, data related to the entities and counts of their incidence in specific text areas.

Chemicals array fields -

1.  Title count: Count of occurrences of the chemical entity in the title
2.  Abstract count: Count of occurrences of the chemical entity in the abstract
3.  Description count: Count of occurrences of the chemical entity in the Description
4.  Smiles: “O”: the Smiles string from the chemical entity
5.  Std_inchikey: The inchikey for the chemical entity
6.  Names: An array comprising other names and terms for this chemical
7.
Images: A reference to any images showing this chemical entity
8.  Rgrouptable entries: Any R-groups defined within he patent containing this chemical

entity

9.  Compound_number: Shows the compound number associated with this chemical if any

(US only)

10. Compound_properties: An array recording the properties of the chemical

entity/compound

Compound property array fields –

1.  Type: The quantity type used for this chemical entity/compound
2.  Units : The unit of measurement (paired with the “value” field)
3.  Descriptions :  A description of the chemical
4.  Value: The measured value of the chemical (if any)
5.

Isactivity: indicates if the type corresponds to biological activity data

16. Claims count: The number of claims in the document
17. Independentclaimscount: The number of independent claims
18. Firstclaims: the Full text of the first claim
19. Ultimateowner: The owner of the patent taking reassignments into account
20. Score: The search score for the patent – in the publication query this will always be “1”


21. Title: The full text title of the searched patent
22. Claims: The full text claims of the searched patent. This will include markup notation
23. Abstracts: The full text abstract of the searched patent
24. Description: The full text description of the searched patent. This will include markup

notation

25. RelatedDocuments: An array comprising details of any records that share an application

number with the searched patent

26. Rel: The type of document
27. Pub-original: The publication number of the document
28. Pub-date: The publish date of the document

-note: where the text is drawn from a machine translation, “_mt” will be appended to the end of the
title, claims, abstract and description fields.

Call example:

curl -X POST https://origin-api.minesoft.com/publication/ \
-d "id=US-6938076-B2&bibonly=false" \
-H "Content-Type: application/x-www-form-urlencoded" \
-H "Authorization: Bearer ORIGIN_API_KEY"

Call Response:
The call response can be seen using the api test application here:

Origin-API - Test (minesoft.com)

And entering the fields as shown in the screenshot below once you have been assigned a valid API
key:










Bulkpublications call:
This call method allows the user to return a set of up to 100 publications. Users can define if they
wish to return all data including full-text fields or limit the response to bibliographic fields only using
the Boolean bibonly field in the call.

The main query is a string of patent ids (patent numbers) separated by comma’s.

Call Fields:
•
•  Bibonly: a true/false field to determine whether the full-text fields will be included in the

ids: The list of comma-separated patent numbers that will be bulk-extracted in the response.

response (description and claims).

Call Example:

curl -X POST https://origin-api.minesoft.com/bulkpublications/ \
-d "ids=US-10875091-B2%2C+US-6938076-B2&bibonly=false" \
-H "Content-Type: application/x-www-form-urlencoded" \
-H "Authorization: Bearer ORIGIN_API_KEY"

Response fields:

-

See publications response fields.



















Query call:
The query call is used to retrieve a list of publications that match the query used in the call method.

These publications can either be returned as the ID/Publication number and score only, or the call
can return the bibliographic fields listed under the Publication call method (excluding the Claims and
Description fields, as these are not included in the bibliographic data).  The query string must
conform to Minesoft origin search language – for more information on Minesoft search language
please see the Origin helpwebsite here:

Search Language (minesoft.com)

Call Fields:

•  Query:  The origin search language query that returns the documents statistics will be run

on. This query must be written in Origin command line search language. For more
information on Origin search language, please see here: Search Language (minesoft.com)
•  Start: The start position from which results should start to be returned. E.g. if a query has

100 results sorted by relevance and the user has already retrieved results1-10 they could run
the same query and begin at start position 11 to retrieve 11-20.
•  Rows: The maximum number of rows to return in the response.
•  Sort: Determines the sort order of results. Results can be sorted by their search score, their

publication or application dates and alphabetically by their owner names.

•  Group: Determines whether the results are sorted as individual publications or grouped into
simple or extended families, with one result returned comprising each family if one of the
family options is selected.

•  Fl: Controls the fields to be returned in the response. There are two possible values, “pn”
which will return only the patent number and the search score of each record returned by
the query, or “biblio” which will return all bibliographic fields for each result.

Call Example:
curl -X POST https://origin-api.minesoft.com/query/ \
-d "query=pn%3DUS6938076&start=0&rows=20&sort=score&group=publication&fl=pn" \
-H "Content-Type: application/x-www-form-urlencoded" \
-H "Authorization: Bearer ORIGIN-API-KEY"

Response fields:
Biblio:

-

See Publication query above for field list (minus Claims and Description fields)

PN:

•
Id: The patent number of the publication
•  Score: The search score of the publication




Response example:
{
"numFound": 1,
"start": 0,
"maxScore": 1,
"numFoundExact": true,
"docs": [
{
"id": "US-6938076-B2",
"score": 1
}
]
}






















Stats Call:
The call method generates a statistical breakdown of a set of search results by either one or two
dimensions. The call must use a valid Origin search query in order to function. For guidance on Origin
search language please access the Origin helpfiles here: Search Language (minesoft.com)

The second dimension is optional, and if left unset the data will be sorted into groups for the first
dimension selected only.

The limits refer to the number of groups related to each dimension that should be generated in the
output, for example if limit1 is set to 10 and f1 is set to country, then the top ten countries by
number of records found in your search.

Call fields:

•  Query: The origin search language query that returns the documents statistics will be run on.
This query must be written in Origin command line search language. For more information
on Origin search language, please see here: Search Language (minesoft.com)

•  Group: Determines whether the results should be grouped as individual publication, simple

families or extended families.

•  F1: The first dimension used to group results into buckets
•
Limit1: the number of buckets created for dimension 1
•  F2: The second dimension to group results into bucket
•
Limit2: The number of buckets created for dimension 2

Call example:
curl -X POST https://origin-api.minesoft.com/stats/ \
-d
"query=pa%3Ddyson&group=publication&f1=ipctechnologyfield&limit1=3&f2=agents_name&li
mit2=3" \
-H "Content-Type: application/x-www-form-urlencoded" \
-H "Authorization: Bearer ORIGIN-API-KEY"

Response fields:

•  Count: Total count of publications returned by the search (this may be greater than the sum

of the buckets if the number of buckets was insufficient to display all buckets for the selected
dimensions)

•  Dimension1: This field name will be replaced by the dimension selected as dimension 1 eg

•

“Ipctechnologyfield” in example
(Dim 1) Buckets: This is an array comprising of one set of fields for each bucket returned for
dimension 1, split by the buckets for dimension2 (if set)

Buckets array fields:

•  Val: The field value for each bucket within dimension 1, in the example these are

technology fields

•  Count: the number of records associated with this bucket
•  Dimension 2: This field name will be replaced by the dimension selected as dimension 2

e.g. “agents” in example

•  Buckets: This is an array comprising of one set of fields for each bucket returned for

dimension 2.

o

(Dim 2) Buckets array fields:

o  Val: The field value for each bucket within dimension 2, in the example these are
agent names. Non Latin characters will be represented by the codes for their
symbols.

o  Count: the number of records associated with this bucket

Response example:
{
"count": 21313,
"ipctechnologyfield": {
"buckets": [
{
"val": "Furniture, games",
"count": 7510,
"agents_name": {
"buckets": [
{
"val": "SPRUSON & FERGUSON",
"count": 614
},
{
"val": "\u5f1f\u5b50\u4e38 \u5065",
"count": 442
},
{
"val": "\u5009\u6fa4 \u4f0a\u77e5\u90ce",
"count": 411
}
]
}
},
{
"val": "Other consumer goods",
"count": 2788,
"agents_name": {
"buckets": [
{
"val": "Chen Jian",
"count": 242
},
{
"val": "\u9648\u9498",
"count": 242
},
{
"val": "\u5009\u6fa4 \u4f0a\u77e5\u90ce",


"count": 178
}
]
}
},
{
"val": "Electrical machinery, apparatus, energy",
"count": 2743,
"agents_name": {
"buckets": [
{
"val": "\uc720\ubbf8\ud2b9\ud5c8\ubc95\uc778",
"count": 223
},
{
"val": "\u5009\u6fa4 \u4f0a\u77e5\u90ce",
"count": 187
},
{
"val": "\u677e\u4e0b \u6e80",
"count": 179
}
]
}
}
]
}
}













Lastmodified Call:
The last modified call returns the most recent last created and last modified IDs from the database

A valid API key only is required to run this method, and it will return 2 lines only in the response, one
for the last modified load ID and one for the last created load ID.

Call fields:

•  Not applicable – API key only

Call example:
curl -X POST https://origin-api.minesoft.com/lastmodified/ \
-d "" \
-H "Content-Type: application/x-www-form-urlencoded" \
-H "Authorization: Bearer ORIGIN-API-KEY”

Response fields:

•

•

LastCreatedLoadID: The LoadID for the load that most recently created new records in the
database
LastModifiedLoadID: The LoadID for the load that most recently modified existing records in
the database


























Queryupdate Call:
The Queryupdate call will return a list of patent numbers that match the entered query and have
been added/modified after the entered index date.

Call fields:

•  Query: A query in Origin command line format
•  Cursor: The cursor parameter can be usedfor paging until no further records are returned –

used when more results than can be loaded at one time are returned by the query

•  Rows: How many rows to return in the response – upper limit 50,000
•  Sort: Method for sorting the results
•  Fromdateindexed: A date limiter – records returned by this method must have been added

or modified after this date.

Call Example:
This example will return the first 5 records by score

curl -X POST https://origin-api.minesoft.com/queryupdate/ \
-d "query=pa%3Dmoderna&cursor=&rows=5&fromdateindexed=2020-01-01&sort=score" \
-H "Content-Type: application/x-www-form-urlencoded" \
-H "Authorization: Bearer ORIGIN-API-KEY”

Fields returned:

•  Numfound: number of total results returned by the query
•  Cursor: ??
•  Maxscore: the highest query score held among the returned results
•  numfoundExact: ??
•  docs: an array of the publication numbers found by the search that were modified after the

reference date

Response example:
{
"numFound": 1412,
"cursor": "AoIIQSlg\/TFVUy0yMDE3MDE3NTEyOS1BMQ==",
"maxScore": 10.830565,
"numFoundExact": true,
"docs": [












{
"id": "US-20170173128-A1"
},
{
"id": "WO-2013106496-A1"
},
{
"id": "EP-3041934-A1"
},
{
"id": "AU-2014315287-A1"
},
{
"id": "US-20170175129-A1"
}
]
}

Getlinks Call:
This call will generate links to the family tree and original PDF of the searched patent number.

Call Fields:
•

Id: The publication number for which the user wishes to generate links.

Call Example:
curl -X POST https://origin-api.minesoft.com/getlinks/ \
-d "id=US-6938076-B2" \
-H "Content-Type: application/x-www-form-urlencoded" \
-H "Authorization: Bearer ORIGIN-API-KEY"

Fields Returned:

Id: The publication number stated in the call method

•
•  PdfURL: A URL linking to a PDF of the original document (where available) for the publication

stated in the call method

•  FamilyTreeURL: A URL linking to the family tree for the record stated in the call method

Response example:
{
"id": "US-6938076-B2",
"PdfURL": "http:\/\/pdf12.patentorder.com\/temppdf\/US6938076B2.pdf",
"FamilytreeURL":
"https:\/\/www.patdocs.com\/User\/order\/familytree\/patenttree\/index.php?id=47e8308c-
2824-4349-aa46-45273d2b4f3c"
}
