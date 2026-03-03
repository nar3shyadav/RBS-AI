# R.B.S.AI - Real Estate AI Platform

R.B.S.AI is a secure, end-to-end Retrieval-Augmented Generation (RAG) platform tailored for Real Estate Services. It combines a conversational AI experience with a powerful document-based knowledge system, featuring automated Google Drive synchronization and manual document ingestion.

## 🚀 Key Features

- **Hybrid Chat Mode**: Provides a natural conversational AI experience. It acts as a general assistant when no documents are found and automatically switches to document-cited answers when relevant knowledge is available.
- **Microservices Architecture**: Built with 5 specialized services (Identity, API Gateway, Ingestion, RAG, and Frontend).
- **Manual Document Upload**: Direct PDF and DOCX upload (clip icon 📎) for immediate indexing and querying.
- **Google Drive Integration**: Automatic, background synchronization of documents from a specified Drive folder.
- **RBAC Enforcement**: Robust Role-Based Access Control (AGENT, MANAGER, ADMIN) enforced at both the API and database levels.
- **Model Switching**: Dynamic switching between OpenAI GPT-4o-mini and Google Gemini 1.5 Flash via a central configuration service.

---

## 🛠️ Prerequisites

1. **PostgreSQL**: Local instance running on port `5432`.
   - Database name: `rbsai`
   - User: `postgres`
   - Password: `postgres`
2. **API Keys**: Required in the `.env` file (see `.env.example` for full list).
   - `OPENAI_API_KEY`
   - `GEMINI_API_KEY`
   - `PINECONE_API_KEY`
3. **Google Service Account**: A `credentials/service_account.json` file is required for Drive synchronization.

---

## 📦 Local Setup & Run

The platform includes a PowerShell script that automates the setup of all environment variables, dependencies (Node/Python), and service starts.

1. **Clone the repository.**
2. **Configure environment**: Create a `.env` file at the root based on `.env.example`.
3. **Initialize the database** (First time only):
   ```powershell
   cd services/identity
   npm install
   npm run init-db
   ```
4. **Start the platform**:
   ```powershell
   .\run_local.ps1
   ```

All five services will start in independent background windows.
- **Frontend**: [http://localhost:3000](http://localhost:3000)
- **API Gateway**: [http://localhost:4000](http://localhost:4000)

---

## 🏗️ Architecture Matrix

| Service | Technology | Port | Purpose |
| :--- | :--- | :--- | :--- |
| **Frontend** | React + Vite | 3000 | Responsive Chat UI |
| **API Gateway** | Node.js + Express | 4000 | JWT Auth, Rate Limiting, Proxying |
| **Identity Service** | Node.js + PostgreSQL | 4001 | User Auth, RBAC, Model Config |
| **Ingestion Service** | Python (FastAPI) | 4002 | Drive Sync, PDF/DOCX Parsing |
| **RAG Service** | Python (FastAPI) | 4003 | Embedding, Retrieval, Answer Gen |

---

## 📜 License

Distributed under the **MIT License**. See `LICENSE` for more information.
