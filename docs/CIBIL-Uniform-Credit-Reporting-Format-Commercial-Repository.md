# UNIFORM CREDIT REPORTING FORMAT – COMMERCIAL REPOSITORY

Version 3.9  
April 2025

## Contents

|                                                                                   |    |
|-----------------------------------------------------------------------------------|----|
| Revision Control .....                                                            | 03 |
| 1. General Introduction .....                                                     | 08 |
| 2. Description of the File Layout.....                                            | 09 |
| 3. Segment Description of the Commercial Uniform Credit Reporting Format.....     | 11 |
| 4. Format Details – Uniform Credit Reporting Format.....                          | 14 |
| 4.1. Method for Input File Submission .....                                       | 14 |
| 4.2. Formatting of the Uniform Credit Reporting Format .....                      | 14 |
| 4.3. File Naming Convention.....                                                  | 14 |
| 5. Input File Submission Process .....                                            | 16 |
| 6. Important Instructions to be followed while Creating the Data Input File ..... | 17 |
| 7. Commercial Credit Bureau File Format – Data Segments and Data Fields .....     | 19 |
| 7.1 Header Segment (HD) .....                                                     | 19 |
| 7.2 Borrower Segment (BS).....                                                    | 21 |
| 7.3 Address Segment (AS).....                                                     | 24 |
| 7.4 Relationship Segment (RS).....                                                | 26 |
| 7.5 Credit Facility Segment (CR).....                                             | 30 |
| 7.6 Guarantor Segment (GS).....                                                   | 38 |
| 7.7 Security Segment (SS) .....                                                   | 42 |
| 7.8 Dishonour of Cheques Segment (CD).....                                        | 43 |
| 7.9 File Closure Segment (TS) .....                                               | 44 |
| 8. Catalogues .....                                                               | 45 |
| 8.2 Legal Constitution .....                                                      | 45 |
| 8.3 Business Category .....                                                       | 45 |
| 8.4 Business / Industry Type .....                                                | 45 |
| 8.5 Location Type .....                                                           | 46 |
| 8.6 State .....                                                                   | 46 |
| 8.7 Type of Relationship .....                                                    | 47 |
| 8.8 Currency Code.....                                                            | 47 |
| 8.9 Credit Type.....                                                              | 51 |
| 8.10 Asset Classification/ Days Past Due .....                                    | 53 |
| 8.11 Account Status .....                                                         | 53 |
| 8.12 Suit Filed Status.....                                                       | 54 |
| 8.13 Transaction Type Code.....                                                   | 54 |
| 8.14 Security Type.....                                                           | 54 |
| 8.15 Security Classification .....                                                | 54 |
| 8.16 Country Code/ Nationality .....                                              | 55 |
| 8.17 Security Coverage .....                                                      | 58 |
| 8.18 Guarantee Coverage .....                                                     | 58 |
| 8.19 Repayment Frequency .....                                                    | 58 |
| 8.20 Assessment Agency/Authority.....                                             | 59 |
| 8.21 Reason for Dishonour .....                                                   | 59 |
| 9. Appendix A – Allowed and Disallowed Characters.....                            | 60 |
| 10. Annexure B .....                                                              | 61 |
| 12. Annexure C .....                                                              | 62 |
| 13. Annexure D .....                                                              | 63 |

## Revision Control

| Version | Date         | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
|---------|--------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 3.0     | July 2012    | Version 3.0 released                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| 3.1     | January 2016 | <ul style="list-style-type: none"> <li>7 New credit facility types added (LOAN AGAINST SHARES/SECURITIES (9004), Health Finance (9005), Infrastructure Finance (9006), Factoring (9007), Commercial Papers (9008), NCD – Non Convertible Debentures (9009), Unhedged Foreign Currency Exposure (9010), Payment Account (Point Of Sale &amp; Payment Gateways)(9011)</li> <li>Field name in Credit Facility segment changed from Asset Classification to Asset Classification / Days Past Due</li> <li>Note added in Bank Remark Code" of Credit Facility Segment to indicate "Joint" for Joint loans.</li> <li>New field added "Other_BK" for members to report data related to Consortium lending</li> <li>Added new Asset Classification – SMA 0,1, 2 &amp; Doubtful 1, 2, 3 under Asset Classification / Days Past Due catalogue</li> <li>Gender type for Transgender (Relationship segment &amp; Guarantor segment)</li> <li>Restructured Due to Natural Calamity <ul style="list-style-type: none"> <li>Added in Major reasons for Restructuring 02-Restructured due to Natural Calamity</li> <li>Added on Account status 09-Restructured due to Natural Calamity under Account Status catalogue</li> </ul> </li> </ul> |
| 3.2     | Feb 2016     | <ul style="list-style-type: none"> <li>Added new Asset Classification – NPA Non Performing Assets (0012)</li> <li>Unhedged Foreign Currency Exposure Amount (UFCE) &amp; UFCE Date added in Credit Facility Segment</li> </ul>                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 3.2     | Mar 2016     | <p>Description Change for the following fields</p> <ul style="list-style-type: none"> <li>Name of CP issuer - BS Segment - Field No. 4<br/>Field Name: Borrower's Name"</li> <li>CP Amount - "CF Segment - Field No. 5<br/>Field Name: Sanctioned Amount/ Notional Amount of Contract"</li> <li>Issue Date - "CF Segment - Field No. 4<br/>Field Name: Facility / Loan Activation / Sanction Date"</li> <li>Maturity Date - "CF Segment - Field No. 13<br/>Field Name: Loan Expiry / Maturity Date"</li> <li>Name of CRA - "BS Segment- Field No. 24<br/>Field Name: Assessment Agency / Authority"</li> <li>Rating Agency - "BS Segment - Field No. 23<br/>Field Name: Credit Rating"</li> <li>Amount of Default - "CF Segment - Field No. 17<br/>Field Name: Amount Overdue / Limit Overdue"</li> </ul>                                                                                                                                                                                                                                                                                                                                                                                                                    |

| Version | Date       | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
|---------|------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 3.3     | Dec 2018   | <ul style="list-style-type: none"> <li>• ARC Changes in Asset Classification, Credit Type &amp; Account status</li> <li>• ARC related validation included in Annexure B</li> </ul>                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| 3.4     | June 2020  | <ul style="list-style-type: none"> <li>• Seller Financing Credit Type added</li> <li>• GECL Loan in Credit type</li> </ul>                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 3.5     | April 2021 | <ul style="list-style-type: none"> <li>• 'Major reasons for restructuring' will have a new catalogue value, viz., 'Restructured due to COVID-19'</li> </ul>                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 3.6     | May 2022   | <ul style="list-style-type: none"> <li>• Under 7.2 Borrower Segment removed catalogue value 99 Not Classified for field no. 13 Borrower's Legal Constitution. Refer to catalogue master 8.1 Legal Constitution</li> <li>• Under 7.2 Borrower Segment, changed field no. 27 from filler to "when available" field "CKYC".</li> <li>• Under 7.2 Borrower Segment, changed field no. 12 "Other ID" to "Udyam Registration Number".</li> <li>• Under 7.3 Address Segment added catalogue value - 06 Mortgage Property Address for field no. 2 Borrower Office Location type. Refer to catalogue master 8.4 Location Type.</li> <li>• Segment 7.4 Relationship Segment is mandatory <ul style="list-style-type: none"> <li>○ Field no. 10 Gender changed from 'when available' to 'required conditionally' for RS Field ID #3 Related Type 2 (Resident Indian Individual) or 4 (Foreign/Non-Resident Indian Individual)</li> <li>○ Field no. 13 Date of Birth changed from 'when available' to 'required conditionally' for RS Field ID #3 Related Type 2 (Resident Indian Individual) or 4 (Foreign/Non-Resident Indian Individual)</li> <li>○ Field no. 14 PAN changed from 'when available' to 'required conditionally'. Required to be reported for RS Field ID #3 Related Type = 1 (Business Entity Registered in India) OR RS Field ID #3 Related Type 2 (Resident Indian Individual) and none of the other IDs mentioned in Field Nos. 15,16,17,18,19 is provided.</li> <li>○ Field no. 15 Voter ID changed from 'when available' to 'required conditionally' for RS Field ID #3 Related Type 2 (Resident Indian Individual) and none of the other IDs mentioned in Field Nos. 14,16,17,18,19 is provided.</li> <li>○ Field no. 16 Passport Number changed from 'when available' to 'required conditionally' for RS Field ID #3 Related Type 2 (Resident Indian Individual) or 4 (Foreign/Non-Resident Indian Individual) and none of the other IDs mentioned in Field Nos. 14,15,17,18,19 is provided.</li> <li>○ Field no. 17 Driving License ID changed from 'when available' to 'required conditionally' for RS Field ID #3 Related Type 2 (Resident Indian Individual) or 4 (Foreign/Non-Resident</li> </ul> </li> </ul> |

| Version | Date | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
|---------|------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|         |      | <p>Indian Individual) and none of the other IDs mentioned in Field Nos. 14,15,16,18,19 is provided.</p> <ul style="list-style-type: none"> <li>○ Field no. 18 UID changed from 'when available' to 'required conditionally' for RS Field ID #3 Related Type 2 (Resident Indian Individual) and none of the other IDs mentioned in Field Nos. 14,15,16,17,19 is provided.</li> <li>○ Field no. 19 Ration Card No. changed from 'when available' to 'required conditionally' for RS Field ID #3 Related Type 2 (Resident Indian Individual) and none of the other IDs mentioned in Field Nos. 14,15,16,17,18 is provided.</li> <li>○ Field no. 31 State/Union Territory changed from 'when available' to 'required conditionally' for RS Field ID #3 Related Type 2 (Resident Indian Individual) and Related Type = 1 (Business Entity Registered in India)</li> <li>○ Field no. 32 PIN Code changed from 'when available' to 'required conditionally' for RS Field ID #3 Related Type 2 (Resident Indian Individual) and Related Type = 1 (Business Entity Registered in India)</li> </ul> <ul style="list-style-type: none"> <li>● Under 7.4 Relationship Segment added catalogue value 70 Karta (HUF) for field no. 4 Relationship. Refer catalogue master 8.6 Type of Relationship.</li> <li>● Under 7.4 Relationship Segment, changed field no. 24 "Other ID" to "when available" "CKYC".</li> <li>● Under 7.4 Relationship Segment, changed field no. 39 from filler field to "when available" for Udyam Registration Number if RS field no.3 is Related Type 2 (Resident Indian Individual) or Related Type = 1 (Business Entity Registered in India).</li> <li>● Under 7.5 Credit Facility Segment added Catalogue value - 12 - Restructured &amp; Closed for field no. 26 Account status. Refer to catalogue master 8.10 Account Status.</li> <li>● Under 7.5 Credit Facility Segment removed Catalogue values Special Mention Accounts (0005), Doubtful (0003) for field no. 15 Asset Classification / Days Past Due (DPD). Refer to catalogue master 8.9 Asset Classification / Days Past Due.</li> <li>● Under 7.5 Credit Facility Segment added Catalogue value Mudra Term Loan (9022), Mudra Working Capital (9023), Temporary Overdraft (9024) for field no. 7 Credit Type. Refer to catalogue master 8.8 Credit Type.</li> <li>● Under 7.5 Credit Facility Segment, field no. 4 Facility/Loan Activation/Sanction Date changed from "When Available" to "Required".</li> <li>● Under 7.6 Guarantor Segment, field no. 37 changed from filler field to "when available" Guarantee Invocation Date field.</li> </ul> |

| Version | Date     | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
|---------|----------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|         |          | <ul style="list-style-type: none"> <li>Under 7.6 Guarantor Segment, field no. 23 changed from “Other ID” to “CKYC”.</li> <li>Under 7.6 Guarantor Segment, added field no. 38 as “when available” for Udyam Registration Number if GS field no.3 is Guarantor Type 2 (Resident Indian Individual) or Guarantor Type = 1 (Business Entity Registered in India).</li> </ul>                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| 3.7     | Feb 2024 | <ul style="list-style-type: none"> <li>Added a new value in 8.11 Suit File Status as per circular from RBI RBI/2022-23/154 DoR.FIN.REC.90/20.16.056/2022-23 dated 13<sup>th</sup> Dec’22. New value added is 05 <b>NCLT/NCLAT Suit Filed</b></li> <li>As per RBI/2023-24/73 DoR.FIN.REC.49/20.16.003/2023-24 dated 26th Oct’23, under 7.3 Address Segment, the “Fax Number” field is renamed to “Email ID”.</li> <li>Fax area code is changed to “Future Use”</li> <li>Annexure B typo errors rectified</li> <li>Annexure C added elaborating the suggested email ID validation rules.</li> <li>Annexure D added mentioning the relationship type that should ideally be reported for which Legal Constitution given RBI’s circular on Data Quality Index for Commercial and Microfinance Segments by Credit Information Companies (RBI/2023-24/62DoR.FIN.REC.39/ 20.16.056/2023-24) dated 20th Sep’23</li> <li>Removed CD (Compact Disc) as a manual mode of data submission from section 4.1 Method for Input File Submission.</li> <li>Removed Annexure A as it pertained to manual data submission in Compact Discs.</li> </ul> |
| 3.8     | Nov 2024 | <ul style="list-style-type: none"> <li>Updated Section 5 Input File Submission Process, that data / information should be submitted through Secure File Transfer Protocol (SFTP) only. Submission of data through Email, CD, DLT, DAT are not permitted.</li> <li>As per RBI Letter DOR.SIG.FIN.No./20.16.042/2024 -2025 dated 4<sup>th</sup> November 2024 made the following changes: <ul style="list-style-type: none"> <li>Under 8.9 - Credit type, changed description of catalogue value 9007- “Factoring” to “Factoring with Recourse (Seller)”</li> <li>Introduction of a new Catalogue Value in 8.9 -Credit Type “9026 – Factoring without Recourse (Buyer)”</li> <li>Added a comment in the Relationship Segment - For Borrowers with “Factoring without Recourse (Buyer)” Trades, the Relationship Segment is not mandatory, and its weightage is excluded from the DQI (Data Quality Index) calculation.</li> </ul> </li> <li>As per RBI Circular RBI/2024-25/81 DoR.FIN.REC.47/20.16.042/ 2024-25 dated 10<sup>th</sup> October 2024 made the following changes:</li> </ul>                                            |

| Version | Date     | Description                                                                                                                                                                                                        |
|---------|----------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|         |          | <ul style="list-style-type: none"><li>Added a new note in 7.5 Credit Facility Segment for field no. 4 - Facility / Loan Activation / Sanction Date.</li></ul>                                                      |
| 3.9     | Apr 2025 | <ul style="list-style-type: none"><li>Added a new note in 7.5 Credit Facility Segment for field no. 2 – Account Number as per RBI Letter DOR.SIG.No./20.16.042/2025-2026 dated 4<sup>th</sup> April 2025</li></ul> |

## 1. General Introduction

This Guide is for Credit Information Companies (CICs) and its Members only. It must not be modified, copied, reproduced or used in part or whole for any purpose, other than specified. This Guide describes how Members should report corporate credit related information to the CICs. This format should be used for submitting data on all credit facilities in the names of non-individuals only and not for those accounts in the names of individuals. All borrowings in the name of non-individuals, regardless of purpose, should be included in this format. For e.g., a loan to Peter Parker & Co. for the purpose of acquiring a commercial vehicle, for business purpose is to be reported in this format. However, if the same loan were to be in the name of Mr. Peter Parker, the same will not be reported as a Commercial Credit Facility.

CICs will accept data from Members, only in the form of electronic data files hereafter called as "Data Input Files".

Members should read this document carefully before using the Commercial Uniform Credit Reporting Format for the extraction and delivery of data.

The designated personnel from the Systems/ Information Technology Department of the Members must refer to this document in order to develop their data extraction program(s) internally or while using a third party utility.

This document assumes that the reader is familiar with the basic concepts and terms related to credit, data and systems.

## 2. Description of the File Layout

The Data Input File has the following hierarchy:

- **Field:** Refers to a data element
- **Segment:** Refers to a collection of related fields – for e.g., an instance of a Credit Facility Segment
- **Structure:** Refers to an instance of a Credit Facility Segment and all associated Sub-segments (including Subject and Relationship segment(s), Security segment(s) and Guarantor segment(s))

The Data Input File layout has the description of the segments that make up the Commercial Uniform Credit Reporting Format and describes the fields that are contained in each segment. The column headings are consistent throughout the document. The layout and the meaning of column headings are described below:

- **No.:** Sequence number assigned to each field in the segment.
- **Field Name:** The name assigned to each data element requested in the Data Input File.
- **Field Option:**
  - ▶ **Required:** Indicates that the data element for the relevant Field Name is to be compulsorily furnished. Non-submission of a 'Required' data element shall render the Data Input File or the Segment or the Structure defective. This may cause rejection of the Data Input File or the Segment or the Structure based on the assigned severity level
  - ▶ **Required Conditionally:** Indicates that the data element for the relevant Field Name is to be compulsorily furnished based on some condition given in the remarks column. For Example "Business Entity Name" in the "Relationship Segment" is a "Required Conditional" field and is required only when the "Related Type" field in the "Relationship Segment" is reported as "1= Business Entity Registered in India" or "3= Business Entity Registered Outside India". Non-submission of a 'Required Conditionally' data element shall render the Data Input File or the Segment or the Structure defective. This may cause rejection of the Data Input File or the Segment or the Structure based on the assigned severity level
  - ▶ **When Available:** Indicates that the data element is not mandatory. However, it shall be submitted wherever information is available with the Member Branch. Some of the 'When Available' information is considered desirable since it is used as secondary filters in 'Search and Access' process and 'Matching' process of the TransUnion CIBIL system. In case the information on 'When Available' fields is not available, Members are encouraged to capture the same for the new accounts and update the existing accounts in their database
  - ▶ **See Description:** Indicates that Member should refer to the Description column for more instructions. Information shall be furnished in a prescribed manner if certain conditions are met. For example "Borrower D-U-N-S Number" shall be 999999999 if the Member is not aware of a valid D-U-N-S Number assigned to a Borrower by TransUnion CIBIL.

For all the fields, the Member should refer to the Description column for more instructions. For self-explanatory fields, the description would be left blank. Information shall be furnished in a prescribed manner if certain conditions are met. For example "Borrower D-U-N-S Number" shall be 999999999 if the Member is not aware of a valid D-U-N-S Number assigned to a Borrower by TransUnion CIBIL

- **Field Type:** Identifies the data type of each field. These are:
  - ▶ **Text:** fields shall be in capital letters and can contain alpha, numeric, print or alphanumeric characters. (Any printable characters can be used in this type of field i.e. ASCII).
  - ▶ **Numeric:** Only whole numbers (without separators and without decimals i.e. all decimals to be rounded to the nearest whole number) will be accepted
  - ▶ **Date:** All dates should be in DDMMYYYY format. For e.g. 1<sup>st</sup> July 2007 should be denoted as 01072007
  - ▶ **Time:** All time should be in HHMMSS format
- **Field Length:** Indicates the permitted field length applicable for the value of a given Field Name
- **Description:** Contains the instructions to be followed with respect to a Field Name.



# 3. Segment Description of the Commercial Uniform Credit Reporting Format

**Table 1** below describes the various Segments that make up the entire Data Input File.

| Segment Identifier | Segment Name         | Segment Option | Maximum Number of Entries |
|--------------------|----------------------|----------------|---------------------------|
| HD                 | Header               | Required       | 1 per File                |
| BS                 | Borrower             | Required       | n per File                |
| AS                 | Address              | Required       | n per Borrower            |
| RS                 | Relationship         | Required*      | n per Borrower            |
| CR                 | Credit Facility      | Required       | n per Borrower            |
| GS                 | Guarantor            | When Available | n per Credit Facility     |
| SS                 | Security             | When Available | n per Credit Facility     |
| CD                 | Dishonour of Cheques | When Available | n per Credit Facility     |
| TS                 | File Closure         | Required       | 1 per File                |

**Header Segment (HD):** Is a Required Segment and contains the general information about the Data Input File provided by the Member Branch. It occurs only in the BEGINNING of the Data Input File. It should appear only ONCE in the Data Input File and it will precede the other Segments.

**Borrower Segment (BS):** Is a Required Segment and contains general data (identification and location data) for each Borrower. The BS Segment can appear several times in the input file, depending on the number of Borrowers, but without repeating the same Borrower per Branch Code.

**Address Segment (AS):** Is a Required Segment and sub segment of Borrower segment. This segment contains information on Registered, Communication, Warehouse, and Branch addresses related to the Borrower (BS). The AS Segment can appear several times for the same Borrower (BS).

**Relationship Segment (RS):** Is a Required Segment and a sub segment of the Borrower Segment. This Segment contains information on Proprietors, Partners, Holding Companies, Subsidiary Companies and Associated Companies related to the Borrower. It can appear multiple times for a Borrower Segment without repeating the same Relationship for a Subject. Member Branch can report two addresses of the Relationship.

**\*Note:** In lieu of the RBI Letter DOR.SIG.FIN.No./20.16.042/2024-25 dated 4<sup>th</sup> November 2024, for Borrowers reported with new Credit Type "9026 - Factoring without Recourse (Buyer)" trades, the Relationship Segment is not mandatory, and its weightage may not be considered for computation of DQI (Data Quality Index).

**Credit Facility Segment (CR):** Is a Required Segment and contains information on Credit Facility provided to the Borrower. It should appear at least once in the Data Input File but can appear multiple times for each Borrower in the file depending on the number of Credit

Facilities, but without repeating the same Credit Facility per Credit Facility Number per Member Branch's branch.

**Guarantor Segment (GS):** Is a When Available Segment and a sub segment of the Credit Facility Segment. It contains general information of the guarantor(s), if any, for each Credit Facility and can appear multiple times per Credit Facility. Member Branch can report two addresses of the Guarantor in this Segment.

**Security Segment (SS):** Is a When Available Segment and a sub segment of the Credit Facility Segment. It contains details of collateral security provided by the Subject for availing the Credit Facility and can appear multiple times per Credit Facility.

**Cheque Dishonour Segment (CD):** Is a When Available Segment and a sub segment of the Credit Facility Segment. It contains information on cheques dishonoured if any, by a Subject related to a Credit Facility and can appear multiple times per Credit Facility.

**File Closure Segment (TS):** Is a Required Segment and contains summary of the number of Credit Facility Segments reported in the Data Input File. It occurs only in the END of the Data Input File. It should appear only ONCE in the Data Input File and will be the FINAL segment in the Data Input File.

![Diagram of the Uniform Credit Reporting Format structure showing segments and their relationships.](eefe19c5e14dc4d6c316b7f7fbb7d7d7_img.jpg)

The diagram illustrates the structure of the Uniform Credit Reporting Format. It shows a hierarchical relationship between segments:

- Header** (Required, 1 occurrence) is connected to **Borrower** (Required, n occurrences).
- Borrower** is connected to **Address** (Required, n occurrences), **Relationship** (Required, n occurrences), and **Credit Facility** (Required, n occurrences).
- Credit Facility** is connected to **Guarantor** (When Available, n occurrences), **Security** (When Available, n occurrences), and **Dishonour of Cheques** (When Available, n occurrences).
- Header** is also connected to **Trailer** (Required, 1 occurrence).

**Legend:**

- Required:** Indicated by a grey box.
- When Available:** Indicated by a pink box.
- 1:** Indicates Single occurrence of a Segment.
- n:** Indicates Multiple occurrences of a Segment.

Diagram of the Uniform Credit Reporting Format structure showing segments and their relationships.

# 4. Format Details – Uniform Credit Reporting Format

## 4.1. Method for Input File Submission

Data Providers should submit Input Files only in electronic format. CIBIL will not accept data submission by data providers in hard copies (such as printouts, faxes etc.).

Data Providers can submit their Uniform Credit Reporting Format using SFTP.

### Electronic

SFTP (Secured File Transfer Protocol)

## 4.2. Formatting of the Uniform Credit Reporting Format

In the Input File Format, every row corresponds to a Segment and the length of each Segment/ Field can vary. Every instance of a Segment (for e.g. the Borrower Segment details of a borrower) in the Input File should end with a carriage return and line feed [\r\n].

Input File can be reported in either the Fixed Length format or the Delimited format; delimiter being the preferable and recommended format owing to the ease of preparation and processing files in this format.

Please refer to the document “*CIBIL - Commercial IFF - V3 – Fixed Length Format (Jul2012).pdf*” for information on how to report data in Fixed Length format

In the Delimited format a predefined character delimiter separates the Fields. ‘|’ will be used as the delimiter.

When data is not available for a Field, it should be left blank and the delimiter should occur to indicate a null value. In such a case the Input File will contain two consecutive delimiters as in the following example:

```
RS|999999999|2||60||MRS|ANU SACHDEVA||B606,I|||DELHI||DELHI|110048|INDIA|4143143|
```

## 4.3. File Naming Convention

The Input File must always conform to the following naming convention and have a unique file name.

<Member ID>-< Date of file creation & certification in DDMMYYYY format>-<File creation time in HHMMSS format>-<IFF Type ID>.tap

Example – Input file name will be **0000000062-07052024-174052-01.tap** for a file created & certified by Member 0000000062, Created & Certified as on 07052024 (7th May 2024) and Creation time being 174052 (HH 17 MM 40 SS 52)

- ▶ Following are the Input File Format Type ID
  - Commercial IFF

- A Member can submit only its own data directly to the Credit Information Companies (CIC) or a Member Branch can submit data of multiple Branches that may be attached to it. If a Member submits data of multiple Branches following special instructions should be followed:

Consider an example where a Member is submitting data for following Branches for following periods:

|          |                                   |
|----------|-----------------------------------|
| Branch 1 | Period 30 <sup>th</sup> June 2024 |
| Branch 2 | Period 30 <sup>th</sup> June 2024 |

|          |                                   |
|----------|-----------------------------------|
| Branch 3 | Period 31 <sup>st</sup> May 2024  |
| Branch 4 | Period 30 <sup>th</sup> June 2024 |

The Member that submits data to CIC can:

- ▶ Create 4 separate input files corresponding to each Branch respectively in which case instructions 2 and 3 below are redundant.
- ▶ If the Member wishes to merge the data of multiple Branches and submit the same to CICs, then data for the Branches reporting for the same period should be grouped together. Branch 1, Branch 2 and Branch 4 data should be grouped together in an input file since they all have the same reporting period, which shall be reported in HD (Header Segment).
- ▶ A separate input file should be created for Branch 3 data.

# 5. Input File Submission Process

The data / information should be submitted through Secure File Transfer Protocol (SFTP) only. Submission of data through email or Compact Disks (CDs) are not permitted and shall not be accepted by the CICsSFTP address and SFTP user ID and password at the time of Member registration.

The input files:

1. Should be compressed
2. Should be encrypted
3. Should not contain viruses and
4. Should be password protected

The Input File must always confirm to the following naming convention and have a unique file name. File naming convention is important to identify the respective repository in which the data needs to be ingested.

Credit Institution needs to use below naming conventions while submitting data to CICs , this helps CICs to identify whether the submission is for Commercial Credit Information. In case if file is not as per the naming convention, the same shall be rejected by the CIC.

The input file name should conform to this format:

<REPORTING MEMBER ID> - <Date of file creation in DDMMYYYY format> - <File creation time in HHMMSS format> - <IFF Type ID>. tap or .txt or .pgp (encrypted) files

Only computer readable input files will be accepted. Hardcopy or printed form data will not be accepted.

Please note that input files which do not conform to the above media and/or the above conditions will not be accepted by TransUnion CIBIL.

# 6. Important Instructions to be followed while Creating the Data Input File

The following instructions shall be observed strictly and are crucial to properly format data.

- Data Input File should not contain Control Characters such as ~, ^ etc. as this leads to rejection of the entire file
  - Each and every segment should end with a carriage return and line feed [\r\n]
  - Certain fields must have specific values cited in the Catalogues included in this document
  - All Date fields must have a valid calendar date and must be in DDMMYYYY format. For e.g., the date 30th August, 2024 must be reported as 30082024
  - All Time fields must have a valid time and must be in HHMMSS format
- File naming convention should be **<Member ID>-< Date of file creation & certification in DDMMYYYY format>-<File creation time in HHMMSS format>-<IFF Type ID>.tap** or .txt or .gpg (encrypted) files
- Example – Input file name will be **0000000062-07052024-174052-01.tap** for a file created & certified by Member 0000000062, Created & Certified as on 07052024 (7th May 2024) and Creation time being 174052 (HH 17 MM 40 SS 52) IFF type id 01 signifying Commercial.
  - Monetary amounts must be expressed in whole numbers (no decimals and without separators). All the fields except the Account Balance / Limit Utilized /Mark to Market field (Credit Facility Segment (CR)) must be reported as positive. The Account Balance / Limit Utilized /Mark to Market field can have negative value, when a loan/ credit facility is in credit balance. Negative values must be prefixed with a minus symbol at the starting position of the field
  - In case of multiple loans availed by the Borrower from the same Member Branch, then the information on such loans must be reported SEPARATELY as multiple Credit Facility structures
  - If in the Description column, the legend Reserved for future use is displayed, then the corresponding field must be reported blank
  - Segments can appear only in the following sequences:

Table 2

| Segment Identifier | Is a Sub Segment of | Immediate following Segment |
|--------------------|---------------------|-----------------------------|
| HD                 | -                   | BS                          |
| BS                 | HD                  | AS                          |
| AS                 | BS                  | AS/RS                       |
| RS                 | BS                  | RS/CR                       |
| CR                 | BS                  | CR/ GS/ SS/ CD/ BS/ TS      |
| GS                 | CR                  | GS/ SS/CD / CR/ BS/ TS      |
| SS                 | CR                  | SS/ CD/ CR/ BS/ TS          |
| CD                 | CR                  | CD/ CR/ BS/ TS              |
| TS                 | -                   | -                           |

- The system will reject the field(s), segment(s) or structure(s) or the entire file in case of:
  - ▶ If the date fields are not in DDMMYYYY format.
  - ▶ If the Required segments are not present in the input file. For example: if there is no Credit Facility Segment present in the Input File for a Borrower.
  - ▶ If the Required fields do not contain data.
  - ▶ If each and every segment in the input file does not end with carriage return and line feed [\r\n]
  - ▶ If the number of Borrower Segments reported in “Number of Borrower Segments” and/or number of Credit Facility Segments reported in “Number of Credit Facility Segments” fields in the File Closure Segment are not equal to the actual number of Borrower Segments and/or actual number of Credit Facility Segments in the input file.
  - ▶ If the Date reported in Header segment’s “Date of Creation & Certification of Input File” is lesser than the “Reporting/Cycle Date”

# 7. Commercial Credit Bureau File Format – Data Segments and Data Fields

## 7.1 Header Segment (HD)

- Is a Required segment
- Contains the general information about the Data Input File provided by the Member Branch
- It should appear only ONCE in the Data Input File
- Occurs only in the BEGINNING of the Data Input File
- It will precede the other Segments

| No | Field Name                                     | Field Option           | Field Type | Maximum Character Length | Description                                                                                                                                                                                                      |
|----|------------------------------------------------|------------------------|------------|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1. | Segment Identifier                             | Required               | Text       | 2                        | Must contain the value HD                                                                                                                                                                                        |
| 2. | Member ID                                      | Required               | Text       | 10                       | Must contain the Identification Number assigned by BUREAU to the Member.<br><br>If the Member ID changes and the new Member ID is being reported for the first time, complete this field with the new Member ID. |
| 3. | Previous Member ID                             | Required Conditionally | Text       | 10                       | To be used in the immediate submission, following a merger or acquisition between 2 existing Members. Previous Member ID may have to be obtained from TransUnion CIBIL                                           |
| 4. | Date of Creation & Certification of Input File | Required               | Date       | 8                        | Date when the Data Input File was created/ extracted/ generated & certified from the Member Branch's system.<br><br>Must be valid calendar date and in DDMMYYYY format.                                          |

| No | Field Name             | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                                                                                                                                                                   |
|----|------------------------|----------------|------------|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 5. | Reporting Cycle Date / | Required       | Date       | 8                        | <p>Date up to which information is reported. This is not the date on which the Data Input File was created nor the date of extraction.</p> <p>Must be a valid calendar date and in DDMMYYYY format.</p> <p>E.g. ABC Bank reports data as on March 31, 2006, extracts the Data Input File on April 05, 2006 and submits the data to TransUnion CIBIL on April 12, 2006. In this case, the reporting date will be 31032006.</p> |
| 6. | Information Type       | Required       | Text       | 2                        | It should contain 01                                                                                                                                                                                                                                                                                                                                                                                                          |
| 7. | Filler                 | When Available | Text       | 225                      | Reserved for future use. This field is to be left blank                                                                                                                                                                                                                                                                                                                                                                       |


## 7.2 Borrower Segment (BS)

- Is a Required segment
- Contains information on the Borrower
- It should appear only once per each borrower reported
- It can appear multiple times per the Data Input File without repeating the same Borrower per Branch ID

| No. | Field Name                  | Field Option           | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
|-----|-----------------------------|------------------------|------------|--------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1.  | Segment Identifier          | Required               | Text       | 2                        | It must be <b>BS</b> .                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| 2.  | Member Branch Code          | Required               | Text       | 15                       | <p>Identification code of the member's branch where the credit facility has been granted.</p> <p>If the Member Branch code changes and the new Member Branch code is being reported for the first time, complete this field with the new Member Branch code.</p> <p>Provide the old Member Branch code in the Previous Member Branch code.</p>                                                                                                                                                                                          |
| 3.  | Previous Member Branch Code | Required Conditionally | Text       | 15                       | <p>Must contain the previous Identification code of the member's branch where the credit facility had been granted.</p> <p>The Previous Identification Number should be provided in the immediate submission following a change in Member Branch Code due to merger or acquisition or any other reason.</p> <p>Hence, post a merger or acquisition or any such reason prompting a change in the Member Branch Code, the Previous Member Branch Code becomes a Required field in the submission immediately following such a change.</p> |
| 4.  | Borrower's Name             | Required               | Text       | 125                      | Legal Business Name of Borrower. In case of Commercial Paper "Name of the CP Issuer"                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 5.  | Borrower Short Name         | When Available         | Text       | 20                       | Borrower's Short Name                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |

| No. | Field Name                    | Field Option           | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                  |
|-----|-------------------------------|------------------------|------------|--------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 6.  | Company Registration Number   | When Available         | Text       | 30                       | Company Registration Number issued by Registrar of Companies                                                                                                                                                                 |
| 7.  | Date of Incorporation         | When Available         | Date       | 8                        | The date on which the Business is Registered / Incorporated                                                                                                                                                                  |
| 8.  | PAN                           | When Available         | Text       | 15                       | Permanent Account Number issued by Income Tax Authority                                                                                                                                                                      |
| 9.  | CIN                           | When Available         | Text       | 30                       | Corporate Identification Number                                                                                                                                                                                              |
| 10. | TIN                           | When Available         | Text       | 30                       | Tax Identification Number for Non-Individuals issued by Income Tax Authority                                                                                                                                                 |
| 11. | Service Tax #                 | When Available         | Text       | 30                       | Service Tax Registration Number issued by Central Excise Authority                                                                                                                                                           |
| 12. | Udhyam Registration Number    | When Available         | Text       | 30                       | Udhyam Registration Number issued by Ministry of MSME                                                                                                                                                                        |
| 13. | Borrower's Legal Constitution | Required               | Text       | 2                        | Refer to Legal Constitution catalogue on page 45 for a list of valid values.                                                                                                                                                 |
| 14. | Business Category             | Required               | Text       | 2                        | Refer to Business Category catalogue on page 45 for a list of valid values.                                                                                                                                                  |
| 15. | Business/ Industry Type       | Required               | Text       | 2                        | Refer to Business / Industry Type catalogue on page 45 for a list of valid values.                                                                                                                                           |
| 16. | Class of Activity 1           | Required Conditionally | Text       | 5                        | Classification of Activity/Occupation as per Reserve Bank of India, Handbook of Instructions, Basic Statistical Returns 1 and 2, Latest Edition<br>Class of Activity is to be mandatorily reported for Individual borrowers. |
| 17. | Class of Activity 2           | When Available         | Text       | 5                        | Classification of Activity/Occupation as per Reserve Bank of India, Handbook of Instructions, Basic Statistical Returns 1 and 2, Latest Edition                                                                              |

| No. | Field Name                    | Field Option           | Field Type | Maximum Character Length | Description                                                                                                                                                                                                              |
|-----|-------------------------------|------------------------|------------|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 18. | Class of Activity 3           | When Available         | Text       | 5                        | Classification of Activity/Occupation as per Reserve Bank of India, Handbook of Instructions, Basic Statistical Returns 1 and 2, Latest Edition                                                                          |
| 19. | SIC Code                      | When Available         | Text       | 20                       | Standard Industrial Classification code to specify which industry the company belongs to                                                                                                                                 |
| 20. | Sales Figure                  | When Available         | Numeric    | 20                       | Sales Figure as of Previous Financial year (year before the current running financial year) is to be reported.                                                                                                           |
| 21. | Financial Year                | When Available         | Date       | 8                        | Financial year for which Sales information is provided                                                                                                                                                                   |
| 22. | Number of Employees           | When Available         | Numeric    | 8                        | This includes the count of permanent employees                                                                                                                                                                           |
| 23. | Credit Rating                 | When Available         | Text       | 10                       | Credit Rate or Score issued by recognized Assessment agencies or Authorities.<br>In case of Commercial Paper, "Rating Agency" to be reported.                                                                            |
| 24. | Assessment Agency / Authority | Required Conditionally | Text       | 2                        | Report this field when Borrower Level Rating is reported. Refer to <b>8.20 Assessment Agency/Authority</b> on page 59 for a valid list of catalogue values<br>In case of Commercial Papers, "Name of CRA" to be reported |
| 25. | Credit Rating As On           | When Available         | Date       | 8                        | Date Credit Rating was issued                                                                                                                                                                                            |
| 26. | Credit Rating Expiry Date     | When Available         | Date       | 8                        | Date until which the Credit Rating is Valid                                                                                                                                                                              |
| 27. | CYKC                          | When Available         | Text       | 30                       | 14 digit Central KYC (cKYC) managed by Central Registry of Securitization and Asset Reconstruction and Security Interest in India (CERSAI)                                                                               |

## 7.3 Address Segment (AS)

- Is a Required Segment
- This is a sub segment of the Borrower Segment
- It should appear at least once per Borrower
- It can appear multiple times per Borrower

| No. | Field Name                    | Field Option    | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                                                                                                       |
|-----|-------------------------------|-----------------|------------|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1.  | Segment Identifier            | Required        | Text       | 2                        | It must be <b>AS</b> .                                                                                                                                                                                                                                                                                                                                            |
| 2.  | Borrower Office Location Type | Required        | Text       | 2                        | Refer to Location Type catalogue on page 46 for a list of valid values. Registered Address is Mandatory.                                                                                                                                                                                                                                                          |
| 3.  | Borrower Office DUNS Number   | See Description | Text       | 13                       | Report D-U-N-S Number assigned specifically for the Registered Office of the Borrower.<br>If D-U-N-S Number has not been assigned, return 999999999                                                                                                                                                                                                               |
| 4.  | Address Line 1                | Required        | Text       | 200                      | The address is to be parsed logically under the fields Address Line1, Address Line2, Address Line3, City/Town, District, State/ Union Territory. If this is not possible, the entire address should appear in Address Line1. Do not truncate. Use comma separated values. Do not split whole words. If insufficient, please use Address Line 2 and Address Line 3 |
| 5.  | Address Line 2                | When Available  | Text       | 200                      |                                                                                                                                                                                                                                                                                                                                                                   |
| 6.  | Address Line 3                | When Available  | Text       | 200                      |                                                                                                                                                                                                                                                                                                                                                                   |
| 7.  | City/Town                     | When Available  | Text       | 40                       |                                                                                                                                                                                                                                                                                                                                                                   |
| 8.  | District                      | When Available  | Text       | 40                       |                                                                                                                                                                                                                                                                                                                                                                   |
| 9.  | State/Union Territory         | When Available  | Text       | 2                        | Refer to State catalogue on page 46 for a list of valid values.                                                                                                                                                                                                                                                                                                   |
| 10. | Pin Code                      | When Available  | Text       | 6                        |                                                                                                                                                                                                                                                                                                                                                                   |
| 11. | Country                       | When Available  | Text       | 3                        | Report default Value 079 (India).                                                                                                                                                                                                                                                                                                                                 |
| 12. | Mobile Number(s)              | When Available  | Text       | 55                       | Use comma separators for multiple numbers                                                                                                                                                                                                                                                                                                                         |
| 13. | Telephone Area Code           | When Available  | Text       | 6                        |                                                                                                                                                                                                                                                                                                                                                                   |

| No. | Field Name          | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                   |
|-----|---------------------|----------------|------------|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 14. | Telephone Number(s) | When Available | Text       | 55                       | Use comma separators for multiple numbers                                                                                                                                                                                     |
| 15. | Future use          | When Available | Text       | 6                        | Reserved for future use. This field is to be left blank.                                                                                                                                                                      |
| 16. | Email ID            | When Available | Text       | 55                       | Email ID reported with address type 01 Registered Office will be considered for data ingestion.<br>Email ID validations are mentioned in Annexure C. Invalid email ID as per the validations will lead to field level reject. |
| 17. | Filler              | When Available | Text       | 31                       | Reserved for future use. This field is to be left blank.                                                                                                                                                                      |

## 7.4 Relationship Segment (RS)

- Is a Mandatory Segment
- This is a sub segment of the Borrower Segment
- Contains information on Directors, Share Holders, Proprietors, Partners, Trustees, Holding Companies, Subsidiary Companies and Associated Companies related to the Subject
- It can appear multiple times for a Borrower
- In lieu of the RBI letter DOR.SIG.FIN.No./20.16.042/2024-25 dated 4<sup>th</sup> November 2024, for Borrowers reported with new Credit Type “9026 - Factoring without Recourse (Buyer)” trades, the Relationship Segment is not mandatory, and its weightage may not be considered for computation of DQI (Data Quality Index).

| No. | Field Name               | Field Option           | Field Type | Maximum Character Length | Description                                                                                                                                                        |
|-----|--------------------------|------------------------|------------|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1.  | Segment Identifier       | Required               | Text       | 2                        | It must be <b>RS</b> .                                                                                                                                             |
| 2.  | Relationship DUNS Number | See Description        | Text       | 13                       | Report D-U-N-S Number assigned specifically for the Registered Office of the Related Entity.<br>If D-U-N-S Number has not been assigned, return 999999999          |
| 3.  | Related Type             | Required               | Text       | 1                        | 1= Business Entity Registered in India<br>2=Resident Indian Individual<br>3= Business Entity Registered Outside India<br>4= Foreign/Non-Resident Indian Individual |
| 4.  | Relationship             | Required               | Text       | 2                        | Refer to Type of Relationship catalogue on page 47 for a list of valid values.                                                                                     |
| 5.  | Business Entity Name     | Required Conditionally | Text       | 125                      | Required if RS Field ID # 3 =1 or 3                                                                                                                                |
| 6.  | Business Category        | Required Conditionally | Text       | 2                        | Required if RS Field ID # 3 =1 or 3<br>Refer to Business Category catalogue on page 45 for a list of valid values.                                                 |
| 7.  | Business / Industry Type | Required Conditionally | Text       | 2                        | Required if RS Field ID # 3 = 1 or 3<br>Refer to Business / Industry Type catalogue on page 45 for a list of valid values.                                         |
| 8.  | Individual Name Prefix   | When Available         | Text       | 15                       | Mr, Ms, Mrs, Dr, etc., Only when RS Field ID # 3 = 2 or 4                                                                                                          |
| 9.  | Full Name                | Required Conditionally | Text       | 150                      | Required if RS Field ID # 3 =2 or 4                                                                                                                                |

| No. | Field Name                  | Field Option           | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                    |
|-----|-----------------------------|------------------------|------------|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 10. | Gender                      | Required Conditionally | Text       | 2                        | Required if RS Field ID # 3 = 2 or 4<br>01 Male; 02 Female;<br>03 Transgender                                                                                                                                                                                                  |
| 11. | Company Registration Number | When Available         | Text       | 30                       | Report only when RS Field ID # 3 = 1 or 3.<br>Company Registration Number issued by Registrar of Companies                                                                                                                                                                     |
| 12. | Date of Incorporation       | When Available         | Date       | 8                        | Report only when RS Field ID # 3 = 1 or 3.<br>The date on which the Business is Registered / Incorporated                                                                                                                                                                      |
| 13. | Date of Birth               | Required Conditionally | Date       | 8                        | Report if RS Field ID # 3 = 2 or 4                                                                                                                                                                                                                                             |
| 14. | PAN                         | Required Conditionally | Text       | 10                       | Permanent Account Number issued by Income Tax Authority<br>RS Field ID #3 Related Type = 1 (Business Entity Registered in India)<br>OR RS Field ID #3 Related Type 2 (Resident Indian Individual) and none of the other IDs mentioned in Field Nos. 15,16,17,18,19 is provided |
| 15. | Voter ID                    | Required Conditionally | Text       | 30                       | Issued by Election Commission of India<br>Required if RS Field ID #3 Related Type 2 (Resident Indian Individual) and none of the other IDs mentioned in Field Nos. 14,16,17,18,19 is provided                                                                                  |
| 16. | Passport Number             | Required Conditionally | Text       | 30                       | Required if RS Field ID#3= 2 or 4 and none of fields 14,15,17,18,19 is provided                                                                                                                                                                                                |
| 17. | Driving Licence ID          | Required Conditionally | Text       | 30                       | Required if RS Field ID#3= 2 or 4 and none of fields 14,15,16,18,19 is provided                                                                                                                                                                                                |
| 18. | UID                         | Required Conditionally | Text       | 30                       | Issued by Government of India<br>Required if RS Field ID #3 Related Type 2 (Resident Indian Individual) and none of the other IDs                                                                                                                                              |

| No. | Field Name            | Field Option           | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                                                                                                                                                                |
|-----|-----------------------|------------------------|------------|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|     |                       |                        |            |                          | mentioned in Field Nos. 14,15,16,17,19 is provided                                                                                                                                                                                                                                                                                                                                                                         |
| 19. | Ration Card No        | Required Conditionally | Text       | 30                       | Required if RS Field ID #3 Related Type 2 (Resident Indian Individual) and none of the other IDs mentioned in Field Nos. 14,15,16,17,18 is provided                                                                                                                                                                                                                                                                        |
| 20. | CIN                   | When Available         | Text       | 30                       | Corporate Identification Number                                                                                                                                                                                                                                                                                                                                                                                            |
| 21. | DIN                   | When Available         | Text       | 12                       | Director Identification Number issued by Ministry of Company Affairs.<br>Only when RS Field ID # 3 = 2 or 4                                                                                                                                                                                                                                                                                                                |
| 22. | TIN                   | When Available         | Text       | 30                       | Tax Identification Number for Non-Individuals issued by Income Tax Authority                                                                                                                                                                                                                                                                                                                                               |
| 23. | Service Tax #         | When Available         | Text       | 30                       | Service Tax Registration Number issued by Central Excise Authority                                                                                                                                                                                                                                                                                                                                                         |
| 24. | CKYC                  | When Available         | Text       | 30                       | 14 digit Central KYC (CKYC) managed by Central Registry of Securitization and Asset Reconstruction and Security Interest in India (CERSAI)                                                                                                                                                                                                                                                                                 |
| 25. | Percentage of Control | When Available         | Text       | 6                        | Percentage of shares owned by Borrower in Related Business Entity or Percentage of shares owned by Related Person/ Business Entity in the Borrower, as the case may be. Example: submit 9999 for 99.99% or 10000 for 100.00%                                                                                                                                                                                               |
| 26. | Address Line 1        | Required               | Text       | 200                      | The address is to be parsed logically under the fields Address Line1, Address Line2, Address Line3, City/Town, District, State/ Union Territory. If this is not possible, the entire address should appear in Address Line1. In such case report City/Town Name appropriately, without truncating or splitting into the next field. Do not truncate. Use comma separated values. Do not split whole words. If insufficient |
| 27. | Address Line 2        | When Available         | Text       | 200                      |                                                                                                                                                                                                                                                                                                                                                                                                                            |
| 28. | Address Line 3        | When Available         | Text       | 200                      |                                                                                                                                                                                                                                                                                                                                                                                                                            |

| No. | Field Name                | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                            |
|-----|---------------------------|----------------|------------|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|     |                           |                |            |                          | please use Address Line2 and Address Line 3                                                                                                                                            |
| 29. | City/Town                 | When Available | Text       | 40                       |                                                                                                                                                                                        |
| 30. | District                  | When Available | Text       | 40                       |                                                                                                                                                                                        |
| 31. | State/Union Territory     | Required       | Text       | 2                        | Report for 1= Business Entity Registered in India<br>2=Resident Indian Individual<br>Refer to State catalogue on page 42 for a list of valid values.                                   |
| 32. | Pin Code                  | Required       | Text       | 6                        | Report for 1= Business Entity Registered in India<br>2=Resident Indian Individual                                                                                                      |
| 33. | Country                   | When Available | Text       | 3                        | Report for 1= Business Entity Registered in India<br>2=Resident Indian Individual.<br>Refer to Country Code/ Nationality catalogue on page 55 for a list of valid values.              |
| 34. | Mobile Number(s)          | When Available | Text       | 55                       | Use comma separators for multiple numbers                                                                                                                                              |
| 35. | Telephone Number(s)       | When Available | Text       | 55                       | Use comma separators for multiple numbers                                                                                                                                              |
| 36. | Telephone Area Code       | When Available | Text       | 6                        |                                                                                                                                                                                        |
| 37. | Fax Number(s)             | When Available | Text       | 55                       | Use comma separators for multiple numbers                                                                                                                                              |
| 38. | Fax Area Code             | When Available | Text       | 6                        |                                                                                                                                                                                        |
| 39. | Udyam Registration Number | When Available | Text       | 30                       | Udyam Registration Number issued by Ministry of MSME. Report if RS field no.3 is Related Type 2 (Resident Indian Individual) or Related Type = 1 (Business Entity Registered in India) |

## 7.5 Credit Facility Segment (CR)

- Is a Required Segment
- This is a sub segment of the Borrower Segment
- It must appear at least once per Borrower
- It can appear multiple times per Borrower
- In lieu of the RBI Circular RBI/2024-25/81 DoR.FIN.REC.47/20.16.042/2024-25 dated 10<sup>th</sup> October 2024, all CIs whose licence or CoR has been cancelled by the RBI shall continue to report credit information of the borrowers onboarded and reported to CICs prior to cancellation of their licence or CoR to all the four CICs till the loan lifecycle is completed or the credit institution is wound up, whichever is earlier.

| No. | Field Name                                     | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                                                                                                                                                       |
|-----|------------------------------------------------|----------------|------------|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1.  | Segment Identifier                             | Required       | Text       | 2                        | It must be <b>CR</b>                                                                                                                                                                                                                                                                                                                                                                                              |
| 2.  | Account Number                                 | Required       | Text       | 25                       | Account Number assigned by the Member to the Borrower.<br>Note: In case CR Field ID # 7 = 0200 (Overdraft) provide overall facility number and NOT the individual drawdown number.<br>For account type credit card or similar credit types, CIs shall submit account number which is different from credit card number.                                                                                           |
| 3.  | Previous Account Number                        | When Available | Text       | 25                       | Previous Credit Facility Number where Credit Facility Number is reassigned/changed                                                                                                                                                                                                                                                                                                                                |
| 4.  | Facility / Loan Activation / Sanction Date     | Required       | Date       | 8                        | Date on which the Credit Facility was first activated by the Member.<br>In case of Renewal, report the renewal date in CF Field ID # 14<br>In case of Commercial Paper the 'Issue Date' is to be given.<br>For CIs whose licence or CoR has been cancelled by the RBI, sanctioned date reported for a Credit Facility must be older than licence or CoR cancelled date of the CI, else it will lead to rejection. |
| 5.  | Sanctioned Amount/ Notional Amount of Contract | Required       | Numeric    | 20                       | Sanctioned/ Approved amount of loan/credit as at the end of reporting period. In case of Derivative, the Notional Amount of the contract has to be given.                                                                                                                                                                                                                                                         |



| No. | Field Name                                             | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                                                              |
|-----|--------------------------------------------------------|----------------|------------|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|     |                                                        |                |            |                          | In case of Commercial Paper, the amount of CP to be given.<br>Note:<br><input checked="" type="checkbox"/> This amount must be positive and specified in the base currency (Currency reported in Currency Code field) in which the Credit Facility was granted.                                                          |
| 6.  | Currency Code                                          | Required       | Text       | 3                        | Refer to "Currency Code" catalogue on page 47 for a list of valid values.<br>Note: The Currency mentioned in this field is linked only to the Sanctioned Amount / Notional Amount of Contract                                                                                                                            |
| 7.  | Credit Type                                            | Required       | Text       | 4                        | Refer to<br><br>Credit Type catalogue on page 51 for a list of valid values.                                                                                                                                                                                                                                             |
| 8.  | Tenure / Weighted Average maturity period of Contracts | When Available | Numeric    | 3                        | Number of months the Credit facility is extended / Weighted Average maturity period of Contracts for Derivatives only. If the number of Months exceeds 999, report 999.                                                                                                                                                  |
| 9.  | Repayment Frequency                                    | Required       | Text       | 2                        | Refer to Repayment Frequency catalogue on Page 58 for the list of valid values                                                                                                                                                                                                                                           |
| 10. | Drawing Power                                          | Required       | Numeric    | 20                       | Drawing Power as computed by the Member                                                                                                                                                                                                                                                                                  |
| 11. | Current Balance / Limit Utilized / Mark to Market      | Required       | Numeric    | 20                       | In case of credit balance, please prefix negative sign. In case of Derivative, Mark to Market has to be reported.<br>Note: This field must have the current balance in INR - Indian Rupees.<br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field |

| No. | Field Name                                             | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                                                                                                                                                       |
|-----|--------------------------------------------------------|----------------|------------|--------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 12. | Notional Amount of Out-standing Restructured Contracts | When Available | Numeric    | 20                       | Report Notional Amount of Out-standing Contracts which has been restructured. This field is applicable for Derivatives only.<br><br>Note: This amount must be positive and must contain the notional amount in INR - Indian Rupees.<br><br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field                                              |
| 13. | Loan Expiry / Maturity Date                            | When Available | Date       | 8                        | Expected date of Maturity of the loan. Should be reported for all the facilities except revolving facilities without expiry date.<br><br>In case of Commercial Papers, the "Maturity Date: is to be given.                                                                                                                                                                                                        |
| 14. | Loan Renewal Date                                      | When Available | Date       | 8                        | Expected date of Renewal of the loan. To be reported for all revolving credit facilities.                                                                                                                                                                                                                                                                                                                         |
| 15. | Asset Classification/Days Past Due (DPD)               | Required       | Text       | 4                        | Refer to<br><br>Asset Classification catalogue on page 53 for a list of valid values.                                                                                                                                                                                                                                                                                                                             |
| 16. | Asset Classification Date                              | When Available | Date       | 8                        | Should be the first effective date when the account moved to other than "Standard" for the first time.                                                                                                                                                                                                                                                                                                            |
| 17. | Amount Overdue / Limit Overdue                         | Required       | Numeric    | 20                       | The amount that has been overdue in the account. If no overdue amount then "0" needs to be populated<br><br>Note: This amount must be positive and must contain the amount overdue in INR - Indian Rupees.<br><br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field<br><br>In case of Commercial Papers, "Amount of Default" to be given. |
| 18. | Overdue Bucket 01 ( 1 – 30 days)                       | When Available | Numeric    | 20                       | Report the Amount Overdue between 1 – 30 days                                                                                                                                                                                                                                                                                                                                                                     |

| No. | Field Name                            | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                     |
|-----|---------------------------------------|----------------|------------|--------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|     |                                       |                |            |                          | Note: This amount must be positive and must contain the amount overdue in INR - Indian Rupees.<br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field                                                     |
| 19. | Overdue Bucket 02<br>( 31 – 60 days)  | When Available | Numeric    | 20                       | Report the Amount Overdue between 31 – 60 days<br>Note: This amount must be positive and must contain the amount overdue in INR - Indian Rupees.<br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field   |
| 20. | Overdue Bucket 03<br>( 61 – 90 days)  | When Available | Numeric    | 20                       | Report the Amount Overdue between 61 – 90 days<br>Note: This amount must be positive and must contain the amount overdue in INR - Indian Rupees.<br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field   |
| 21. | Overdue Bucket 04<br>(91 – 180 days)  | When Available | Numeric    | 20                       | Report the Amount Overdue between 91 – 180 days<br>Note: This amount must be positive and must contain the amount overdue in INR - Indian Rupees.<br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field  |
| 22. | Overdue Bucket 05<br>(Above 180 days) | When Available | Numeric    | 20                       | Report the Amount Overdue for more than 180 days<br>Note: This amount must be positive and must contain the amount overdue in INR - Indian Rupees.<br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field |

| No. | Field Name          | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                                                                      |
|-----|---------------------|----------------|------------|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 23. | High Credit         | When Available | Numeric    | 20                       | <p>Highest amount of credit used by borrower during the reported period</p> <p>Note: This amount must be positive and must contain the Highest credit in INR - Indian Rupees.</p> <p>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field</p>               |
| 24. | Installment Amount  | When Available | Numeric    | 20                       | <p>Amount paid by the Borrower to the Member for repayment of the Credit Facility</p> <p>Note: This amount must be positive and must contain the Installment amount in INR - Indian Rupees.</p> <p>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field</p> |
| 25. | Last Repaid Amount  | When available | Numeric    | 20                       | <p>The latest amount paid by the borrower</p> <p>Note: This amount must be positive and must contain the last repaid amount in INR - Indian Rupees.</p> <p>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field</p>                                         |
| 26. | Account Status      | Required       | Text       | 2                        | Refer to Account Status catalogue on page 53 for a list of valid values.                                                                                                                                                                                                                                                         |
| 27. | Account Status Date | When Available | Date       | 8                        | The date on which the account status is effective from.                                                                                                                                                                                                                                                                          |
| 28. | Written Off Amount  | When Available | Numeric    | 20                       | <p>Amount written off from the overall liability</p> <p>Note: This amount must be positive and must contain the Written off amount in INR - Indian Rupees.</p> <p>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field</p>                                  |

| No.   | Field Name                            | Field Option           | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                            |
|-------|---------------------------------------|------------------------|------------|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 29.   | Settled Amount                        | When Available         | Numeric    | 20                       | Amount paid in full settlement of overdue loans<br><br>Note: This amount must be positive and must contain the Settled amount in INR - Indian Rupees.<br><br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field |
| 30.   | Major reasons for Restructuring       | When Available         | Text       | 2                        | 01= Restructured due to Non-Performance<br><br>02= Restructured due to Natural Calamity<br><br>03= Restructured due to COVID-19<br><br>99= Others                                                                                                                                      |
| 31.   | Amount of Contracts Classified as NPA | When Available         | Numeric    | 20                       | Applicable for Derivatives only<br><br>Note: This amount must be positive and must contain the amount in INR - Indian Rupees.<br><br>If the Credit Facility is sanctioned in a foreign currency, the equivalent amount in INR should be reported in this field                         |
| 32. 0 | Asset based Security coverage         | When Available         | Text       | 2                        | Refer to Security Coverage catalogue on page 58 for a list of valid values.                                                                                                                                                                                                            |
| 33.   | Guarantee Coverage                    | When Available         | Text       | 2                        | Refer to Guarantee Coverage catalogue on page 58 for a list of valid values.                                                                                                                                                                                                           |
| 34.   | Bank Remark Code                      | When Available         | Text       | 100                      | Free text for banks to provide any comments<br><br><b>Report "JOINT" in case of Joint Loans against both the borrower &amp; the Co-borrower(s).</b>                                                                                                                                    |
| 35.   | Wilful Default Status                 | Required               | Numeric    | 1                        | 0 = Not Wilful Defaulter;<br>1 = Wilful Defaulter                                                                                                                                                                                                                                      |
| 36.   | Date Classified as Wilful Default     | Required Conditionally | Date       | 8                        | Date on which the Member classified the Account as being in wilful default. This field must be reported when Wilful Default Status is reported as "1- Wilful Defaulter"                                                                                                                |

| No. | Field Name            | Field Option         | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                    |
|-----|-----------------------|----------------------|------------|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 37. | Suit Filed Status     | When Available       | Text       | 2                        | Refer to Suit Filed Status catalogue on page 54 for a list of valid values.                                                                                                                                                                                                    |
| 38. | Suit Reference Number | Required Conditional | Text       | 25                       | Internal reference number to the suit filed.<br><br>This field must be reported when there is a Suit Filed (Suit Filed status other than 00 - Not a Suit Filed Case)                                                                                                           |
| 39. | Suit Amount in Rupees | Required Conditional | Numeric    | 20                       | The total amount for which the suit has been filed.<br><br>This field must be reported when there is a Suit Filed (Suit Filed status other than 00 - Not a Suit Filed Case)<br><br>Note: This amount must be positive and must contain the Suit amount in INR - Indian Rupees. |
| 40. | Date of Suit          | Required Conditional | Date       | 8                        | Date when suit was admitted by Authority<br><br>This field must be reported when there is a Suit Filed (Suit Filed status other than 00 - Not a Suit Filed Case)                                                                                                               |
| 41. | Dispute ID No.        | When Available       | Text       | 20                       | This field should be filled only when the Dispute is raised and is not applicable for regular submission. The Dispute ID would be provided by TransUnion CIBIL upon registering a dispute.                                                                                     |
| 42. | Transaction Type Code | When Available       | Text       | 2                        | Refer to Transaction Type Code catalogue on page 544 for a list of valid values.<br><br>This field should by default have the value "01 – Normal Submission"                                                                                                                   |
| 43. | OTHER_BK              | When Available       | Text       | 42                       | Name of other Banks/ FIs.<br><br>The names of other Banks/FIs from which the party has availed credit facility should be indicated. Multiple Banks/FIs may be provided separated by commas and in abbreviated form.                                                            |

| No. | Field Name    | Field Option   | Field Type | Maximum Character Length | Description                                                 |
|-----|---------------|----------------|------------|--------------------------|-------------------------------------------------------------|
| 44. | UFCE (Amount) | When Available | Numeric    | 20                       | <b>Future Use</b> (Unhedged Foreign Currency Exposure)      |
| 45. | UFCE Date     | When Available | Date       | 8                        | <b>Future Use</b> (Unhedged Foreign Currency Exposure Date) |

## 7.6 Guarantor Segment (GS)

- Is a When Available Segment This is a sub segment of the Credit Facility Segment
- Contains general information of the guarantor(s), if any, for each Credit Facility
- It can appear multiple times per Credit Facility

| No. | Field Name                  | Field Option           | Field Type | Maximum Character Length | Description                                                                                                                                                          |
|-----|-----------------------------|------------------------|------------|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1.  | Segment Identifier          | Required               | Text       | 2                        | It must be <b>GS</b> .                                                                                                                                               |
| 2.  | Guarantor DUNS Number       | See Description        | Text       | 13                       | Report D-U-N-S Number assigned specifically for the Registered Office of the Guarantor.<br>If D-U-N-S Number has not been assigned, return 999999999                 |
| 3.  | Guarantor Type              | Required               | Text       | 1                        | 1= Business Entity Registered in India<br>2= Resident Indian Individual<br>3= Business Entity Registered Outside India<br>4= Foreign/ Non-Resident Indian Individual |
| 4.  | Business Category           | Required               | Text       | 2                        | Required if GS Field ID # 3 = 1 or 3. Refer to Business Category catalogue on page 45 for a list of valid values.                                                    |
| 5.  | Business / Industry Type    | Required               | Text       | 2                        | Required if GS Field ID # 3 = 1 or 3. Refer to Business / Industry Type catalogue on page 45 for a list of valid values.                                             |
| 6.  | Guarantor Entity Name       | Required Conditionally | Text       | 125                      | Required if GS Field ID # 3 = 1 or 3                                                                                                                                 |
| 7.  | Individual Name Prefix      | When Available         | Text       | 15                       | Mr, Ms, Mrs, Dr, etc., Only when GS Field ID # 3 = 2 or 4                                                                                                            |
| 8.  | Full Name                   | Required Conditionally | Text       | 150                      | Required if GS Field ID # 3 = 2 or 4                                                                                                                                 |
| 9.  | Gender                      | When Available         | Text       | 2                        | Only When GS Field ID # 3 = 2 or 4<br>01 Male; 02 Female;<br>03 Transgender                                                                                          |
| 10. | Company Registration Number | When Available         | Text       | 30                       | Report only when GS Field ID # 3 = 1 or 3.<br>Company Registration Number issued by Registrar of Companies                                                           |

| No. | Field Name            | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                |
|-----|-----------------------|----------------|------------|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------|
| 11. | Date of Incorporation | When Available | Date       | 8                        | Report only when GS Field ID # 3 = 1 or 3.<br>The date on which the Business is Registered / Incorporated                                  |
| 12. | Date of Birth         | When Available | Date       | 8                        | Report only when GS Field ID # 3 = 2 or 4.                                                                                                 |
| 13. | PAN                   | When Available | Text       | 10                       | Permanent Account Number issued by Income Tax Authority                                                                                    |
| 14. | Voter ID              | When Available | Text       | 30                       | Issued by Election Commission of India<br>Only when GS Field ID # 3 = 2 or 4                                                               |
| 15. | Passport Number       | When Available | Text       | 30                       | Only when GS Field ID # 3 = 2 or 4                                                                                                         |
| 16. | Driving Licence ID    | When Available | Text       | 30                       | Only when GS Field ID # 3 = 2 or 4                                                                                                         |
| 17. | UID                   | When Available | Text       | 30                       | Issued by Government of India<br>Only when GS Field ID # 3 = 2 or 4                                                                        |
| 18. | Ration Card No        | When Available | Text       | 30                       | Only when GS Field ID # 3 = 2 or 4                                                                                                         |
| 19. | CIN                   | When Available | Text       | 30                       | Corporate Identification Number                                                                                                            |
| 20. | DIN                   | When Available | Text       | 12                       | Director Identification Number issued by Ministry of Company Affairs.<br>Only when GS Field ID # 3 = 2 or 4                                |
| 21. | TIN                   | When Available | Text       | 30                       | Tax Identification Number for Non-Individuals issued by Income Tax Authority                                                               |
| 22. | Service Tax #         | When Available | Text       | 30                       | Service Tax Registration Number issued by Central Excise Authority                                                                         |
| 23. | CKYC                  | When Available | Text       | 30                       | 14 digit Central KYC (CKYC) managed by Central Registry of Securitization and Asset Reconstruction and Security Interest in India (CERSAI) |
| 24. | Address Line 1        | Required       | Text       | 200                      | The address is to be parsed logically under the fields Address Line1, Address Line2, Address Line3,                                        |
| 25. | Address Line 2        | When Available | Text       | 200                      |                                                                                                                                            |

| No. | Field Name            | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                                                                                                                                                                                                         |
|-----|-----------------------|----------------|------------|--------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 26. | Address Line 3        | When Available | Text       | 200                      | City/Town, District, State/ Union Territory. If this is not possible, the entire address should appear in Address Line1. In such case report City/Town Name appropriately, without truncating or splitting into the next field. Do not truncate. Use comma separated values. Do not split whole words. If insufficient, please use Address Line2 and Address Line 3 |
| 27. | City/Town             | When Available | Text       | 40                       |                                                                                                                                                                                                                                                                                                                                                                     |
| 28. | District              | When Available | Text       | 40                       |                                                                                                                                                                                                                                                                                                                                                                     |
| 29. | State/Union Territory | When Available | Text       | 2                        | Report for 1= Business Entity Registered in India<br>2=Resident Indian Individual<br>Refer to State catalogue on page 46 for a list of valid values.                                                                                                                                                                                                                |
| 30. | Pin Code              | When Available | Text       | 6                        | Report for 1= Business Entity Registered in India<br>2=Resident Indian Individual                                                                                                                                                                                                                                                                                   |
| 31. | Country               | When Available | Text       | 3                        | Report for 1= Business Entity Registered in India<br>2=Resident Indian Individual.<br>Refer to Country Code/ Nationality catalogue on page 55 for a list of valid values.                                                                                                                                                                                           |
| 32. | Mobile Number(s)      | When Available | Text       | 55                       | Use comma separators for multiple numbers                                                                                                                                                                                                                                                                                                                           |
| 33. | Telephone Area Code   | When Available | Text       | 6                        |                                                                                                                                                                                                                                                                                                                                                                     |
| 34. | Telephone Number(s)   | When Available | Text       | 55                       | Use comma separators for multiple numbers                                                                                                                                                                                                                                                                                                                           |
| 35. | Fax Area Code         | When Available | Text       | 6                        |                                                                                                                                                                                                                                                                                                                                                                     |
| 36. | Fax Number(s)         | When Available | Text       | 55                       | Use comma separators for multiple numbers                                                                                                                                                                                                                                                                                                                           |



| No. | Field Name                | Field Option   | Field Type | Maximum Character Length | Description                                                                                                                                                                                |
|-----|---------------------------|----------------|------------|--------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 37. | Guarantee Invocation Date | When Available | Text       | 58                       | To be used for storing Guarantee Invocation Date                                                                                                                                           |
| 38. | CKYC                      | When Available | Text       | 30                       | Udyam Registration Number issued by Ministry of MSME. Report if GS field no.3 is Guarantor Type 2 (Resident Indian Individual) or Guarantor Type = 1 (Business Entity Registered in India) |

## 7.7 Security Segment (SS)

- Is a When Available Segment
- This is a sub segment of the Credit Facility Segment
- It can appear multiple times per Credit Facility

| No. | Field Name              | Field Option   | Field Type | Maximum Character Length | Description                                                                      |
|-----|-------------------------|----------------|------------|--------------------------|----------------------------------------------------------------------------------|
| 1.  | Segment Identifier      | Required       | Text       | 2                        | It must be SS                                                                    |
| 2.  | Value of Security       | Required       | Numeric    | 20                       | Value of the Security as on the date of Valuation.                               |
| 3.  | Currency Type           | Required       | Text       | 3                        | Refer to "Currency Code" catalogue on page47 for a list of valid values.         |
| 4.  | Type of Security        | Required       | Text       | 3                        | Refer to Security Type catalogue on page 54 for a list of valid values.          |
| 5.  | Security Classification | Required       | Text       | 2                        | Refer to Security Classification catalogue on page54 for a list of valid values. |
| 6.  | Date of Valuation       | When Available | Date       | 8                        | The latest date on which the valuation was done.                                 |
| 7.  | Filler                  | When Available | Text       | 38                       | Reserved for future use. This field is to be left blank.                         |

## 7.8 Dishonour of Cheques Segment (CD)

- Is a When Available Segment
- This is a sub segment of the Credit Facility Segment
- Contains information on cheques dishonoured, if any, by a Subject related to a Credit Facility
- It can appear multiple times per Credit Facility
- Only Cheques dishonoured due to Insufficient Funds or Closed Accounts need to be reported

| No. | Field Name                  | Field Option           | Field Type | Maximum Character Length | Description                                                                   |
|-----|-----------------------------|------------------------|------------|--------------------------|-------------------------------------------------------------------------------|
| 1.  | Segment Identifier          | Required               | Text       | 2                        | It must be CD                                                                 |
| 2.  | Date of Dishonour           | Required               | Date       | 8                        | Mention the cycle in which the cheque has been dishonoured                    |
| 3.  | Amount                      | Required               | Numeric    | 20                       | Amount of the cheque dishonored                                               |
| 4.  | Instrument / Cheque Number  | Required               | Text       | 30                       |                                                                               |
| 5.  | Number of times dishonoured | Required               | Numeric    | 10                       | Number of times the cheque was dishonoured                                    |
| 6.  | Cheque Issue Date           | Required Conditionally | Date       | 8                        | To be provided only in case of single cheque dishonoured.                     |
| 7.  | Reason for Dishonour        | Required               | Text       | 2                        | Refer to catalogue Reason for Dishonour on page 59 for a valid list of values |
| 8.  | Filler                      | When Available         | Text       | 18                       | Reserved for future use. This field is to be left blank.                      |

## 7.9 File Closure Segment (TS)

- Is a Required segment
- Contains summary of the number of Credit Facility Segments reported in the Data Input File
- Occurs only in the END of the Data Input File
- It should appear only ONCE in the Data Input File
- It will be the FINAL segment in the Data Input File

| No. | Field Name                         | Field Option   | Field Type | Maximum Character Length | Description                                                   |
|-----|------------------------------------|----------------|------------|--------------------------|---------------------------------------------------------------|
| 1.  | Segment identifier                 | Required       | Text       | 2                        | It must be <b>TS</b>                                          |
| 2.  | Number of Borrower Segments        | Required       | Numeric    | 10                       | Total number of Borrower Segments reported in the file        |
| 3.  | Number of Credit Facility Segments | Required       | Numeric    | 15                       | Total number of Credit Facility Segments reported in the file |
| 4.  | Filler                             | When Available | Text       | 65                       | Reserved for future use. This field is to be left blank.      |

# 8 Catalogues

## 8.2 Legal Constitution

| Code | Constitution                         |
|------|--------------------------------------|
| 11   | Private Limited                      |
| 12   | Public Limited                       |
| 20   | Business Entities Created by Statute |
| 30   | Proprietorship                       |
| 40   | Partnership                          |
| 50   | Trust                                |
| 55   | Hindu Undivided Family               |
| 60   | Co-operative Society                 |
| 70   | Association of Persons               |
| 80   | Government                           |
| 85   | Self Help Group                      |

## 8.3 Business Category

| Code | Description |
|------|-------------|
| 01   | MSME        |
| 02   | SME         |
| 03   | Micro       |
| 04   | Small       |
| 05   | Medium      |
| 06   | Large       |
| 07   | Others      |

## 8.4 Business / Industry Type

| Code | Description      |
|------|------------------|
| 01   | Manufacturing    |
| 02   | Distribution     |
| 03   | Wholesale        |
| 04   | Trading          |
| 05   | Broking          |
| 06   | Service Provider |
| 07   | Importing        |

| Code | Description |
|------|-------------|
| 08   | Exporting   |
| 09   | Agriculture |
| 10   | Dealers     |
| 11   | Others      |

## 8.5 Location Type

| Code | Description                  |
|------|------------------------------|
| 01   | Registered Office – Required |
| 02   | Branch / Regional Office     |
| 03   | Warehouse                    |
| 04   | Plant / Factory Address      |
| 05   | Others                       |
| 06   | Mortgage Property address    |

## 8.6 State

| Code | Description                 | Code | Description    |
|------|-----------------------------|------|----------------|
| 01   | Andaman and Nicobar Islands | 19   | Madhya Pradesh |
| 02   | Andhra Pradesh              | 20   | Maharashtra    |
| 03   | Arunachal Pradesh           | 21   | Manipur        |
| 04   | Assam                       | 22   | Meghalaya      |
| 05   | Bihar                       | 23   | Mizoram        |
| 06   | Chandigarh                  | 24   | Nagaland       |
| 07   | Chhattisgarh                | 25   | New Delhi      |
| 08   | Dadra and Nagar Haveli      | 26   | Orissa         |
| 09   | Daman and Diu               | 27   | Puducherry     |
| 10   | Goa                         | 28   | Punjab         |
| 11   | Gujarat                     | 29   | Rajasthan      |
| 12   | Haryana                     | 30   | Sikkim         |
| 13   | Himachal Pradesh            | 31   | Tamil Nadu     |
| 14   | Jammu and Kashmir           | 32   | Tripura        |
| 15   | Jharkhand                   | 33   | Uttar Pradesh  |
| 16   | Karnataka                   | 34   | Uttarakhand    |
| 17   | Kerala                      | 35   | West Bengal    |
| 18   | Lakshadweep                 | 36   | Telangana      |

## 8.7 Type of Relationship

| Code | Relationship              |
|------|---------------------------|
| 10   | Shareholder               |
| 11   | Holding Company           |
| 12   | Subsidiary Company        |
| 20   | Proprietor                |
| 30   | Partner                   |
| 40   | Trustee                   |
| 51   | Promoter Director         |
| 52   | Nominee Director          |
| 53   | Independent Director      |
| 54   | Director - Since Resigned |
| 55   | Individual Member of SHG  |
| 56   | Other Director            |
| 60   | Others                    |
| 70   | Karta (HUF)               |

## 8.8 Currency Code

| Code | Description                     | Code | Description         |
|------|---------------------------------|------|---------------------|
| ADF  | Andorran Franc                  | LSL  | Lesotho Loti        |
| ADP  | Andorran Peseta                 | LTL  | Lithuanian Litas    |
| AED  | (United) Arab Emirates Dirham   | LUF  | Luxembourg Franc    |
| AED  | United Arab Emirates Dirham     | LVL  | Latvian Lats        |
| AFA  | Afghanistan Afghani             | LYD  | Libyan Dinar        |
| ALL  | Albanian Lek                    | MAD  | Moroccan Dirham     |
| ANG  | (Netherlands) Antillian Guilder | MGF  | Malagasy Franc      |
| ANG  | Netherlands Antillian Guilder   | MMK  | Myanmar Kyat        |
| AON  | Angolan New Kwanza              | MNT  | Mongolian Tugrik    |
| ARA  | Argentine Austral               | MOP  | Macau Pataca        |
| ARS  | Argentine Peso                  | MRO  | Mauritanian Ouguiya |
| ATS  | Austrian Schilling              | MTL  | Maltese Lira        |
| AUD  | Australian Dollar               | MUR  | Mauritius Rupee     |
| AWG  | Aruban Florin (old guilder)     | MVR  | Maldiva Rufiyaa     |
| BBD  | Barbados Dollar                 | MWK  | Malawi Kwacha       |
| BDT  | Bangladeshi Taka                | MXP  | Mexican Peso        |

| Code | Description           | Code | Description            |
|------|-----------------------|------|------------------------|
| BEF  | Belgian Franc         | MYR  | Malaysian Ringgit      |
| BGL  | Bulgarian Lev         | MZM  | Mozambique Metical     |
| BHD  | Bahraini Dinar        | NAD  | Namibian Dollar        |
| BIF  | Burundi Franc         | NGN  | Nigerian Naira         |
| BMD  | Bermudian Dollar      | NIO  | Nicaraguan Cordoba Oro |
| BND  | Brunei Dollar         | NLG  | Netherlands Guilder    |
| BOB  | Bolivian Boliviano    | NLG  | Dutch Guilder          |
| BRC  | Brazilian Cruzeiro    | NOK  | Norwegian Kroner       |
| BRL  | Brazilian Real        | NPR  | Nepalese Rupee         |
| BSD  | Bahamian Dollar       | NZD  | New Zealand Dollar     |
| BTN  | Bhutan Ngultrum       | OMR  | Omani Riyal            |
| BWP  | Botswana Pula         | PAB  | Panamanian Balboa      |
| BZD  | Belize Dollar         | PEN  | Peruvian Nuevo Sol     |
| CAD  | Canadian Dollar       | PGK  | Papua New Guinea Kina  |
| CHF  | Swiss Franc           | PHP  | Philippine Peso        |
| CLP  | Chilean Peso          | PKR  | Pakistan Rupee         |
| CNY  | Chinese Yuan Renminbi | PLZ  | Polish Zloty           |
| COP  | Colombian Peso        | PTE  | Portugese Escudo       |
| CRC  | Costa Rican Colon     | PYG  | Paraguay Guarani       |
| CSK  | Czech Koruna          | QAR  | Qatari Rial            |
| CUP  | Cuban Peso            | ROL  | Romanian Leu           |
| CVE  | Cape Verde Escudo     | RUB  | Russian Rouble         |
| CYP  | Cyprus Pound          | SAR  | Saudi Riyal            |
| DEM  | German Mark           | SBD  | Solomon Isl. Dollar    |
| DJF  | Djibouti Franc        | SCR  | Seychelles Rupee       |
| DKK  | Danish Krone          | SDD  | Sudanese Dinar         |
| DOP  | Dominican Peso        | SDP  | Sudanese Pound         |
| DZD  | Algerian Dinar        | SEK  | Swedish Krona          |
| ECS  | Ecuador Sucre         | SGD  | Singapore Dollar       |
| EEK  | Estonian Kroon        | SHP  | St. Helena Pound       |
| EGP  | Egyptian Pound        | SIT  | Slovenian Tolar        |
| ESP  | Spanish Peseta        | SKK  | Slovak Koruna          |
| ETB  | Ethiopian Birr        | SLL  | Sierra Leone           |

| Code | Description          | Code | Description                                                                                           |
|------|----------------------|------|-------------------------------------------------------------------------------------------------------|
| EUR  | Euro                 | SOS  | Somali Schilling                                                                                      |
| FIM  | Finnish Markka       | SRG  | Suriname Guilder                                                                                      |
| FJD  | Fiji Dollar          | STD  | Sao Tome and Principe Dobra                                                                           |
| FKP  | Falkland Isl.Pound   | SVC  | El Salvador Colon                                                                                     |
| FRF  | French Franc         | SYP  | Syrian Pound                                                                                          |
| GBP  | British Pound        | SZL  | Swaziland Lilangeni                                                                                   |
| GBP  | Pound Sterling       | THB  | Thai Baht                                                                                             |
| GBP  | United Kingdom Pound | TND  | Tunisian Dinar                                                                                        |
| GHC  | Ghanaian Cedi        | TOP  | Tongan Pa'anga                                                                                        |
| GIP  | Gibraltar Pound      | TRL  | Turkish Lira                                                                                          |
| GMD  | Gambian Dalasi       | TTD  | Trinidad and Tobago Dollar                                                                            |
| GNF  | Guinea Franc         | TWD  | Taiwan Dollar                                                                                         |
| GRD  | Greek Drachma        | TZS  | Tanzanian Schilling                                                                                   |
| GTQ  | Guatemalan Quetzal   | UAG  | Ukraine Hryvnia                                                                                       |
| GWP  | Guinea-Bissau Peso   | UAK  | Ukraine Karbovanets                                                                                   |
| GYD  | Guyan Dollar         | UGS  | Uganda Schilling                                                                                      |
| HKD  | Hong Kong Dollar     | USD  | US Dollar                                                                                             |
| HNL  | Honduran Lempira     | UYP  | Uruguayan Peso                                                                                        |
| HRK  | Croatian Kuna        | VEB  | Venezuelan Bolivar                                                                                    |
| HTG  | Haitian Gourde       | VND  | Vietnamese Dong                                                                                       |
| HUF  | Hungarian Forint     | VUV  | Vanuatu Vatu                                                                                          |
| IDR  | Indonesian Rupiah    | WST  | Samoan Tala                                                                                           |
| IEP  | Irish Punt           | XAF  | CFA Franc BEAC (for Cameroon, the Central African Republic, Chad, Congo, Equatorial Guinea and Gabon) |
| ILS  | Israeli New Shekel   | XAF  | Cameroon: CFA Franc BEAC                                                                              |
| INR  | Indian Rupee         | XAF  | The Central African Republic: CFA Franc BEAC                                                          |
| IQD  | Iraqi Dinar          | XAF  | Chad: CFA Franc BEAC                                                                                  |
| IRR  | Iranian Rial         | XAF  | Congo: CFA Franc BEAC                                                                                 |
| ISK  | Iceland Krona        | XAF  | Equatorial Guinea: CFA Franc BEAC                                                                     |
| ITL  | Italian Lira         | XAF  | Gabon: CFA Franc BEAC                                                                                 |
| JMD  | Jamaican Dollar      | XAG  | Silver (oz.)                                                                                          |

| Code | Description                 | Code | Description                                                                             |
|------|-----------------------------|------|-----------------------------------------------------------------------------------------|
| JOD  | Jordanian Dinar             | XAU  | Gold (oz.)                                                                              |
| JPY  | Japanese Yen                | XOF  | Benin: CFA Franc BCEAO                                                                  |
| KES  | Kenyan Shilling             | XOF  | Burkina Faso: CFA Franc BCEAO                                                           |
| KHR  | Kampuchean (Cambodian) Riel | XOF  | CFA Franc BCEAO (for Benin, Burkina Faso, Cote D'Ivoire, Mali, Niger, Senegal and Togo) |
| KHR  | Kampuchean (Cambodian) Riel | XOF  | Mali: CFA Franc BCEAO                                                                   |
| KMF  | Comoros Franc               | XOF  | Niger: CFA Franc BCEAO                                                                  |
| KPW  | North Korean Won            | XOF  | Cote D'Ivoire: CFA Franc BCEAO                                                          |
| KRW  | Korean Won                  | XOF  | Senegal: CFA Franc BCEAO                                                                |
| KWD  | Kuwaiti Dinar               | XOF  | Togo: CFA Franc BCEAO                                                                   |
| KYD  | Cayman Islands Dollar       | XPD  | Palladium (oz.)                                                                         |
| KZT  | Kazakhstan Tenge            | XPT  | Platinum (oz.)                                                                          |
| LAK  | Lao Kip                     | YUN  | Yugoslav Dinar                                                                          |
| LBP  | Lebanese Pound              | ZAR  | South African Rand                                                                      |
| LKR  | Sri Lanka Rupee             | ZMK  | Zambian Kwacha                                                                          |
| LRD  | Liberian Dollar             | ZWD  | Zimbabwe Dollar                                                                         |



## 8.9 Credit Type

| Code | Description                                                          |
|------|----------------------------------------------------------------------|
| 0100 | Cash credit                                                          |
| 0200 | Overdraft                                                            |
| 0300 | Demand loan                                                          |
| 0310 | Loan extended through credit cards                                   |
| 0410 | Medium term loan (period above 1 year and up to 3 years)             |
| 0420 | Long term loan (period above 3 years)                                |
| 0500 | Packing credit (all export pre-shipment finance)                     |
| 0610 | Export bills purchased                                               |
| 0620 | Export bills discounted                                              |
| 0630 | Export bills advanced against                                        |
| 0640 | Advances against export cash incentives and duty draw-back claims    |
| 0710 | Inland bills purchased                                               |
| 0720 | Inland bills discounted                                              |
| 0800 | Advances against import bills                                        |
| 0900 | Foreign currency cheques TCS/DDS/TTS/MTS purchased                   |
| 1000 | Lease finance                                                        |
| 1100 | Hire purchase                                                        |
| 2000 | Bank guarantee                                                       |
| 2100 | Deferred payment guarantee                                           |
| 3000 | Letters of credit                                                    |
| 3100 | Corporate credit card                                                |
| 4000 | Commercial vehicle loan                                              |
| 4100 | Equipment financing (construction office medical)                    |
| 5000 | Unsecured business loan                                              |
| 5100 | Short term loan (less than 1 year)                                   |
| 5200 | Aggregation of all fund based facilities                             |
| 5300 | Aggregation of all non fund based facilities                         |
| 5400 | Facilities interchange between fund & non fund based                 |
| 5500 | Derivatives                                                          |
| 5600 | Plain vanilla forex forward contracts                                |
| 5700 | Plain vanilla int rate swap(all including INR as coupon)             |
| 5800 | Plain vanilla foreign currency option (including INR cross currency) |

| Code | Description                                                                       |
|------|-----------------------------------------------------------------------------------|
| 5900 | Complex int rate deriv with optionalities                                         |
| 6000 | Any complex derivative loan involving foreign currency with option                |
| 6100 | Contracts on past performance – imports                                           |
| 6200 | Contracts on past performance – exports                                           |
| 9000 | Aggregate of all borrowings due to filing of suit                                 |
| 9001 | Auto Loan                                                                         |
| 9002 | Property Loan                                                                     |
| 9003 | Gold Loan                                                                         |
| 9004 | Loan Against Shares/Securities                                                    |
| 9005 | HealthCare Finance                                                                |
| 9006 | Infrastructure Finance                                                            |
| 9007 | Factoring with Recourse (Seller)                                                  |
| 9008 | Commercial Paper                                                                  |
| 9009 | NCD – Non Convertible Debentures                                                  |
| 9010 | Unhedged Foreign Currency Exposure                                                |
| 9011 | Payment Account (Point of Sale & Payment Gateways)                                |
| 9012 | Current Loan                                                                      |
| 9013 | ARC – Secured Loan (refer Annex. B for validations)                               |
| 9014 | ARC – Unsecured Loan (refer Annex. B for validations)                             |
| 9015 | Seller Financing Soft ("Seller Financing Soft" NOT TO BE USED for loan reporting) |
| 9020 | Seller Financing                                                                  |
| 9021 | GECL Loan                                                                         |
| 9022 | Mudra Term Loan                                                                   |
| 9023 | Mudra Working Capital                                                             |
| 9024 | Temporary Overdraft                                                               |
| 9026 | Factoring without Recourse (Buyer)                                                |
| 9999 | Others                                                                            |

## 8.10 Asset Classification/ Days Past Due

| Code | Description                                                                                                                                     |
|------|-------------------------------------------------------------------------------------------------------------------------------------------------|
| 0001 | Standard                                                                                                                                        |
| 0002 | Sub-standard                                                                                                                                    |
| 0004 | Loss                                                                                                                                            |
| 0006 | SMA 0 – Principal or interest payment not overdue for more than 30 days but account showing signs of incipient stress.                          |
| 0007 | SMA 1 – Principal or interest payment overdue between 31-60 days                                                                                |
| 0008 | SMA 2 – Principal or interest payment overdue between 61 – 90 days, and NA (Not applicable)                                                     |
| 0009 | Doubtful -1                                                                                                                                     |
| 0010 | Doubtful -2                                                                                                                                     |
| 0011 | Doubtful -3                                                                                                                                     |
| 0012 | Non-Performing Assets (NPA)                                                                                                                     |
| 0013 | ARC Loan (refer Annex. B for validations)                                                                                                       |
| 1001 | 1 Day Past Due                                                                                                                                  |
| 1002 | 2 Days Past Due                                                                                                                                 |
| 1nnn | Nnn Days Past Due<br><b>Note: Nnn is the actual number of days.</b><br><b>E.g., report 1214, if the the number of days past due is 214 days</b> |
| 1999 | 999 or above Days Past Due                                                                                                                      |
| 1000 | 0 Day Past Due                                                                                                                                  |

## 8.11 Account Status

| Code | Description                                  |
|------|----------------------------------------------|
| 01   | Open                                         |
| 02   | Closed By Payment                            |
| 03   | Settled & Closed                             |
| 04   | Restructured                                 |
| 05   | Written Off                                  |
| 06   | Settled Post Write Off                       |
| 07   | Invoked                                      |
| 08   | Devolved                                     |
| 09   | Restructured Due to Natural Calamity         |
| 10   | Sold to ARC (refer Annex. B for validations) |
| 11   | Purchase from Bank                           |

| Code | Description           |
|------|-----------------------|
| 12   | Restructured & Closed |

## 8.12 Suit Filed Status

| Code | Description            |
|------|------------------------|
| 00   | Not a Suit Filed Case  |
| 01   | Suit Filed             |
| 02   | Trial in Progress      |
| 03   | Decree issued by court |
| 04   | Execution of Decree    |
| 05   | NCLT/NCLAT Suit Filed  |

## 8.13 Transaction Type Code

| Code | Description       |
|------|-------------------|
| 01   | Normal Submission |
| 02   | Dispute Corrected |
| 03   | Dispute Rejected  |

## 8.14 Security Type

| Code | Description                                      |
|------|--------------------------------------------------|
| 001  | Cash/ Bullion/ Bank Deposits                     |
| 002  | Shares/ Bonds/ Securities                        |
| 003  | Inventory (Raw Material, WIP and Finished Goods) |
| 004  | Accounts Receivable                              |
| 005  | Other Current Assets                             |
| 006  | Plant & Machinery and Equipment                  |
| 007  | Land & Buildings                                 |
| 008  | Other Fixed Assets                               |
| 009  | Other Assets                                     |
| 010  | Aggregate of all Current Assets                  |
| 011  | Aggregate of all Fixed Assets                    |

## 8.15 Security Classification

| Code | Description             |
|------|-------------------------|
| 01   | Primary – First Charge  |
| 02   | Primary – Second Charge |

| Code | Description                |
|------|----------------------------|
| 03   | Primary – Third Charge     |
| 04   | Primary – Parri Passu      |
| 21   | Collateral – First Charge  |
| 22   | Collateral – Second Charge |
| 23   | Collateral – Third Charge  |
| 24   | Collateral – Parri Passu   |

## 8.16 Country Code/ Nationality

| Code | Description            | Code | Description                     |
|------|------------------------|------|---------------------------------|
| 001  | Afghanistan            | 099  | Libyan Arab Jamahiriya          |
| 002  | Albania                | 100  | Liechtenstein                   |
| 003  | Algeria                | 101  | Lithuania                       |
| 004  | Andorra                | 102  | Luxembourg                      |
| 005  | Angola                 | 103  | Madagascar                      |
| 006  | Antigua and Barbuda    | 104  | Malawi                          |
| 007  | Argentina              | 105  | Malaysia                        |
| 008  | Armenia                | 106  | Maldives                        |
| 009  | Australia              | 107  | Mali                            |
| 010  | Austria                | 108  | Malta                           |
| 011  | Azerbaijan             | 109  | Marshall Islands                |
| 012  | Bahamas                | 110  | Mauritania                      |
| 013  | Bahrain                | 111  | Mauritius                       |
| 014  | Bangladesh             | 112  | Mexico                          |
| 015  | Barbados               | 113  | Micronesia, Federated States of |
| 016  | Belarus                | 114  | Monaco                          |
| 017  | Belgium                | 115  | Mongolia                        |
| 018  | Belize                 | 116  | Morocco                         |
| 019  | Benin                  | 117  | Mozambique                      |
| 020  | Bhutan                 | 118  | Myanmar                         |
| 021  | Bolivia                | 119  | Namibia                         |
| 022  | Bosnia and Herzegovina | 120  | Nauru                           |
| 023  | Botswana               | 121  | Nepal                           |
| 024  | Brazil                 | 122  | Netherlands                     |
| 025  | Brunei Darussalam      | 123  | New Zealand                     |

| Code | Description                           | Code | Description                      |
|------|---------------------------------------|------|----------------------------------|
| 026  | Bulgaria                              | 124  | Nicaragua                        |
| 027  | Burkina Faso                          | 125  | Niger                            |
| 028  | Burundi                               | 126  | Nigeria                          |
| 029  | Cambodia                              | 127  | Norway                           |
| 030  | Cameroon                              | 128  | Oman                             |
| 031  | Canada                                | 129  | Pakistan                         |
| 032  | Cape Verde                            | 130  | Palau                            |
| 033  | Central African Republic              | 131  | Palestinian Authority            |
| 034  | Chad                                  | 132  | Panama                           |
| 035  | Chile                                 | 133  | Papua New Guinea                 |
| 036  | China                                 | 134  | Paraguay                         |
| 037  | Colombia                              | 135  | Peru                             |
| 038  | Comoros                               | 136  | Philippines                      |
| 039  | Congo                                 | 137  | Poland                           |
| 040  | Costa Rica                            | 138  | Portugal                         |
| 041  | Cote d'Ivoire                         | 139  | Qatar                            |
| 042  | Croatia                               | 140  | Republic of Korea                |
| 043  | Cuba                                  | 141  | Republic of Moldova              |
| 044  | Cyprus                                | 142  | Romania                          |
| 045  | Czech Republic                        | 143  | Russian Federation               |
| 046  | Democratic People's Republic of Korea | 144  | Rwanda                           |
| 047  | Democratic Republic of the Congo      | 145  | Saint Kitts and Nevis            |
| 048  | Denmark                               | 146  | Saint Lucia                      |
| 049  | Djibouti                              | 147  | Saint Vincent and the Grenadines |
| 050  | Dominica                              | 148  | Samoa                            |
| 051  | Dominican Republic                    | 149  | San Marino                       |
| 052  | East Timor                            | 150  | Sao Tome and Principe            |
| 053  | Ecuador                               | 151  | Saudi Arabia                     |
| 054  | Egypt                                 | 152  | Senegal                          |
| 055  | El Salvador                           | 153  | Serbia and Montenegro            |
| 056  | Equatorial Guinea                     | 154  | Seychelles                       |
| 057  | Eritrea                               | 155  | Sierra Leone                     |

| Code | Description                | Code | Description                 |
|------|----------------------------|------|-----------------------------|
| 058  | Estonia                    | 156  | Singapore                   |
| 059  | Ethiopia                   | 157  | Slovakia                    |
| 060  | Fiji                       | 158  | Slovenia                    |
| 061  | Finland                    | 159  | Solomon Islands             |
| 062  | France                     | 160  | Somalia                     |
| 063  | Gabon                      | 161  | South Africa                |
| 064  | Gambia                     | 162  | Spain                       |
| 065  | Georgia                    | 163  | Sri Lanka                   |
| 066  | Germany                    | 164  | Sudan                       |
| 067  | Ghana                      | 165  | Suriname                    |
| 068  | Greece                     | 166  | Swaziland                   |
| 069  | Grenada                    | 167  | Sweden                      |
| 070  | Guatemala                  | 168  | Switzerland                 |
| 071  | Guinea                     | 169  | Syrian Arab Republic        |
| 072  | Guinea-Bissau              | 170  | Taiwan                      |
| 073  | Guyana                     | 171  | Tajikistan                  |
| 074  | Haiti                      | 172  | TFYR Macedonia              |
| 075  | Honduras                   | 173  | Thailand                    |
| 076  | Hong Kong                  | 174  | Togo                        |
| 077  | Hungary                    | 175  | Tonga                       |
| 078  | Iceland                    | 176  | Trinidad and Tobago         |
| 079  | India                      | 177  | Tunisia                     |
| 080  | Indonesia                  | 178  | Turkey                      |
| 081  | Iran (Islamic Republic of) | 179  | Turkmenistan                |
| 082  | Iraq                       | 180  | Tuvalu                      |
| 083  | Ireland                    | 181  | Uganda                      |
| 084  | Israel                     | 182  | Ukraine                     |
| 085  | Italy                      | 183  | United Arab Emirates        |
| 086  | Jamaica                    | 184  | United Kingdom              |
| 087  | Japan                      | 185  | United Republic of Tanzania |
| 088  | Jordan                     | 186  | United States of America    |
| 089  | Kazakhstan                 | 187  | Uruguay                     |
| 090  | Kenya                      | 188  | Uzbekistan                  |

| Code | Description                      | Code | Description    |
|------|----------------------------------|------|----------------|
| 091  | Kiribati                         | 189  | Vanuatu        |
| 092  | Kuwait                           | 190  | Venezuela      |
| 093  | Kyrgyzstan                       | 191  | Vietnam        |
| 094  | Lao People's Democratic Republic | 192  | Western Sahara |
| 095  | Latvia                           | 193  | Yemen          |
| 096  | Lebanon                          | 194  | Zambia         |
| 097  | Lesotho                          | 195  | Zimbabwe       |
| 098  | Liberia                          |      |                |

## 8.17 Security Coverage

| Code | Description |
|------|-------------|
| 01   | Full        |
| 02   | Partial     |
| 03   | Nil         |

## 8.18 Guarantee Coverage

| Code | Description |
|------|-------------|
| 01   | Full        |
| 02   | Partial     |
| 03   | Nil         |

## 8.19 Repayment Frequency

| Code | Description |
|------|-------------|
| 01   | Monthly     |
| 02   | Quarterly   |
| 03   | Half yearly |
| 04   | Annual      |
| 05   | On Demand   |
| 06   | Bullet      |
| 07   | Rolling     |
| 08   | Others      |

## 8.20 Assessment Agency/Authority

| Code | Description |
|------|-------------|
| 01   | CARE        |
| 02   | CRISIL      |
| 03   | ICRA        |
| 04   | ONICRA      |
| 05   | SMERA       |
| 06   | Fitch       |
| 07   | Others      |

## 8.21 Reason for Dishonour

| Code | Description        |
|------|--------------------|
| 01   | Insufficient Funds |

# 9 Appendix A – Allowed and Disallowed Characters

Following are the allowed and disallowed characters in the Related Individual Name and Previous Related Individual Name in the Relationship Segment (RS), Guarantor Individual Name and Previous Individual Name of Guarantor in the Guarantor Segment (GU)

| Allowed | Disallowed |
|---------|------------|
| .       | ~          |
| `       | !          |
|         | @          |
| (       | #          |
| )       | \$         |
| [       | %          |
| ]       | ^          |
| {       | &          |
| }       | *          |
| /       | /          |
| \       | \          |
|         | +          |
|         | -          |
|         | :          |
|         | ;          |
|         |            |
|         | <          |
|         | >          |
|         | ?          |
|         | ,          |
|         | —          |

### NOTE:

The front slash (/) and the back slash (\) are allowed only when used with SON OF, WIFE OF and DAUGHTER OF in any of the following ways: S/O, S\O, W/O, W\O, D/O and D\O. In all other situations, their appearance will lead to a rejection of the data.



# 10 Annexure B

Following are the validation when we have ARC data reporting.

- a. If Account status=10, then Current balance must be = 0
- b. If Account status=10, then Amount Overdue must be = 0
- c. If Account status=10, then DPD/AC must be = 1000
- d. If Account status=10, then Date Closed cannot be blank
- e. If Account status=11, then Current balance must be > 0
- f. If Account status=11, then Amount Overdue must be > 0
- g. If Account status=11, then Sanctioned Date cannot be blank

# 12. Annexure C

Recommended checks on email quality:

1. Only one email ID is allowed which must have only one @ symbol and at least one dot (.)
2. Before the @ symbol there must be at least 2 Alphanumeric characters present excluding special characters.
3. After @symbol the domain name begins and must have at least 2 alphanumeric characters.
4. Between the @ symbol and immediate next (.) Dot there must be 2 characters length
5. Alphanumeric value present. Example abc@gmail.com After the (.) there must be at least 2-character Alphanumeric character.
6. Example Kumar@gmail.com / kumar@yahoo.co.in
7. The Email address cannot end with @ symbol or (.) symbol.
8. There cannot be more than two (.) symbol after @ symbol
9. Space is not allowed in email field. If Space is found in middle of email address, it would be rejected
10. Before the @ symbol Special characters such as dots (.), hyphens (-), and underscores (\_) are allowed along with characters [aA-zZ] & [0-9].
11. Email addresses are not case-sensitive

# 13. Annexure D

Legal Constitution and Relationship Type mapping:

|                             |      | Code                                 | 10          | 11              | 12                 | 20         | 30      | 40      | 51                | 52               | 53                   | 54                        | 55                       | 56             | 60     | 70          |
|-----------------------------|------|--------------------------------------|-------------|-----------------|--------------------|------------|---------|---------|-------------------|------------------|----------------------|---------------------------|--------------------------|----------------|--------|-------------|
|                             | Code | Related Party Type                   | Shareholder | Holding Company | Subsidiary Company | Proprietor | Partner | Trustee | Promotor Director | Nominee Director | Independent Director | Director - Since Resigned | Individual Member of SHG | Other Director | Others | Karna (HUF) |
| Borrower Legal Constitution | 11   | Private Limited                      | ✓           | ✓               | ✓                  |            |         |         | ✓                 | ✓                | ✓                    | ✓                         |                          | ✓              |        |             |
|                             | 12   | Public Limited                       | ✓           | ✓               | ✓                  |            |         |         | ✓                 | ✓                | ✓                    | ✓                         |                          | ✓              |        |             |
|                             | 20   | Business Entities Created by Statute | ✓           | ✓               | ✓                  |            |         |         |                   | ✓                | ✓                    | ✓                         |                          | ✓              | ✓      |             |
|                             | 30   | Proprietorship                       |             |                 |                    | ✓          |         |         |                   |                  |                      |                           |                          |                |        |             |
|                             | 40   | Partnership                          |             |                 |                    |            | ✓       |         |                   |                  |                      |                           |                          |                |        |             |
|                             | 50   | Trust                                |             |                 |                    |            |         | ✓       |                   |                  |                      |                           |                          |                |        |             |
|                             | 55   | Hindu Undivided Family               |             |                 |                    |            |         |         |                   |                  |                      |                           |                          |                |        | ✓           |
|                             | 60   | Co-operative Society                 | ✓           |                 |                    |            |         | ✓       | ✓                 | ✓                | ✓                    | ✓                         |                          |                | ✓      |             |
|                             | 70   | Association of Persons               |             |                 |                    |            |         | ✓       |                   |                  |                      |                           |                          |                | ✓      |             |
|                             | 80   | Government                           |             |                 |                    |            |         |         |                   |                  |                      |                           |                          |                | ✓      |             |
|                             | 85   | Self Help Group                      |             |                 |                    |            |         |         |                   |                  |                      |                           | ✓                        |                |        |             |