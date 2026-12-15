# CECEde Monorepo

This repository contains the source code for the Credit Bureau Data Validator application. It is structured as a monorepo with separate backend and frontend projects.

## Project Structure

- `/server`: Python Backend (FastAPI)
- `/client`: React Frontend (Vite + TypeScript)

## Prerequisites

- Python 3.11+
- Node.js (v18+ recommended)
- npm

## Installation & Running

### Backend (Server)

1. Navigate to the server directory:
   ```bash
   cd server
   ```

2. Create a virtual environment (recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the server:
   ```bash
   uvicorn main:app --reload
   ```
   The API will be available at http://localhost:8000.

### Frontend (Client)

1. Navigate to the client directory:
   ```bash
   cd client
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Run the development server:
   ```bash
   npm run dev
   ```
   The application will be available at http://localhost:5173.

## Testing

### Backend
From the `/server` directory:
```bash
python -m pytest
```

### Frontend
From the `/client` directory:
```bash
npm test
```

## Running the consumer engine

From `/server`, with dependencies installed, run the bundled example (five made-up borrowers):

```bash
python -m cecede consumer validate ../examples/consumer/loans.xlsx --mapping ../examples/consumer/lender.yaml --report report.html
python -m cecede consumer emit     ../examples/consumer/loans.xlsx --mapping ../examples/consumer/lender.yaml --out .
```

`validate` prints the record outcomes and the data quality score (RBI Annex V: demographics and trade data, averaged) and can write an HTML report. `emit` also writes the accepted records to a TUDF file named `<member id>-<DDMMYYYY>-<HHMMSS>.txt`. For a real lender, copy `lender.yaml` and map their workbook's column headers to UCRF `segment.tag` targets.

## Running the commercial engine

From `/server`, run the bundled example (the CIBIL commercial sample's two borrowers, laid out as a lender workbook):

```bash
python -m cecede commercial validate ../examples/commercial/loans.xlsx --mapping ../examples/commercial/lender.yaml --layer Base
python -m cecede commercial emit     ../examples/commercial/loans.xlsx --mapping ../examples/commercial/lender.yaml --out .
```

The input can also be an already-delimited UCRF file (`.txt`), with no `--mapping`. `validate` lists findings and, given `--layer` (the reporting member's RBI regulatory layer: Base, Middle, Upper or Top), the RBI Annex VI data quality score. Without `--layer` the score is not computed. `emit` refuses while any record-rejecting finding remains, because commercial findings cannot yet be traced to a single borrower; the example's 9-character dates make it refuse on purpose.
