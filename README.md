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
