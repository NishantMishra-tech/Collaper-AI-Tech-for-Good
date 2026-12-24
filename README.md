# 🌟 Collaper AI — Tech for Good Assistant

> **Built for the App Guru Competition (Theme: Tech for Good)**  
> *Innovate Today, Improve Tomorrow — Solving real-life problems in School & Society.*

---

## 🎯 Problem It Solves (*Tech for Good*)

1. **Equal Access to Quality Education (School-Related Solution):**  
   Many students struggle to get structured NCERT revision notes, practice worksheets, and CBSE-pattern test papers without expensive coaching. **Collaper AI's Education Mode** generates complete, zero-gap NCERT chapter notes, step-by-step solutions, and exam papers with marking schemes for free.
2. **Everyday Digital & Civic Assistance (Society-Related Solution):**  
   Includes dedicated modes for **Emergency Helplines**, **Document Creation** (instant PDF, Word, Excel, and PowerPoint exports), **Maps & Navigation**, and **App Building**—all inside one lightweight desktop interface that runs smoothly even on standard student laptops.

---

## ✨ Key Features

- **🎓 Zero-Gap NCERT Education Studio:** Generates complete chapter notes, practice worksheets with answer keys, and CBSE sample papers without skipping formulas, definitions, or diagrams.
- **📄 Document Studio:** Exports study materials and reports directly into .pdf, .docx, .pptx, and .xlsx formats.
- **🆘 Helpline & Utility Modes:** Quick access to emergency information, navigation assistance, and productivity tools.
- **⚡ Multi-Provider AI Fallback Engine:** Automatically switches across fast Gemini models and open image-generation endpoints (Hugging Face & Cloudflare) for high reliability.
- **🔒 Privacy-First Design:** Includes an **Incognito Mode** and stores API keys locally in  appol.env (excluded from version control).

---

## 🛠️ Tech Stack

- **Language:** Python 3
- **UI Framework:** NiceGUI
- **AI & Vision:** Google Gemini API, Hugging Face Inference API, Cloudflare Workers AI
- **Document Engine:** Custom Python export engine (.pdf, .docx, .pptx, .xlsx)

---

## 🚀 How to Run Locally

1. **Clone the repository:**
   ````bash
   git clone <YOUR_GITHUB_REPO_URL>
   cd <YOUR_REPO_FOLDER>
   `

2. **Install dependencies:**
   ````bash
   pip install nicegui google-generativeai requests
   `

3. **Configure your API keys:**
   Create a file named  appol.env in the root folder and add:
   `env
   GEMINI_API_KEY=your_gemini_api_key_here
   HF_TOKEN=your_huggingface_token_optional
   CF_ACCOUNT_ID=your_cloudflare_id_optional
   CF_API_TOKEN=your_cloudflare_token_optional
   `

4. **Launch Collaper AI:**
   ````bash
   python appl.py
   `
   The app opens automatically in your browser at http://localhost:8501.

---

## 👨‍💻 Developer

- **Name:** Nishant Mishra (Class 7)
- **School:** Shree Swaminarayan Gurukul Public School, Ankleshwar
- **Event:** App Guru Competition 2026 — *Tech for Good*


