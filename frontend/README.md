# Gujarat Exam Practice Agent — Frontend

A professional, responsive web frontend for the Gujarat State Government Exam Practice Agent backend. Built with **HTML, CSS, and vanilla JavaScript** — no build step required.

---

## Features

| Feature | Description |
|---------|-------------|
| **Exam Browser** | Browse all 18+ supported Gujarat state & nursing recruitment exams with smart category filters |
| **Exam Simulation** | Full timed mock tests with countdown timer, question palette, mark-for-review, auto-save |
| **Topic Practice** | Subject/topic drill mode with instant AI feedback and detailed explanations |
| **Rank Climb** | Gamified Sarkari Safar progression ladder with badge unlock milestones |
| **Custom Exam Builder** | 100% customizable tests by syllabus domain, question count, and timer rules |
| **Mobile-First Experience** | Persistent Bottom Navigation Bar, responsive touch cards, and adaptive viewports |
| **Report Cards** | Detailed score breakdown with subject-wise analytics, accuracy metrics, and review mode |
| **Dark Mode** | Seamless light/dark theme toggle (persisted locally) |
| **Accessibility** | ARIA labels, high-contrast focus rings, skip navigation, Gujarati Unicode fonts |

---

## Prerequisites

1. **Python 3.10+** installed
2. **Backend running** on `http://localhost:8888`
3. A modern web browser (Chrome, Firefox, Edge, Safari)
4. *(Optional)* **GEMINI_API_KEY** in backend `.env` for real AI-generated questions

---

## Step-by-Step: How to Run

### Step 1 — Start the Backend

Open a terminal in the **project root** (`Exam/` folder):

```powershell
cd "C:\Users\aashu.baria\backup\Aashu_Baria\R&D\Exam"
```

Create and activate a virtual environment (first time only):

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

Copy environment file and add your Gemini API key (optional but recommended):

```powershell
copy .env.example .env
# Edit .env and set GEMINI_API_KEY=your_key_here
```

Start the FastAPI backend:

```powershell
python index.py
```

You should see:

```
🚀 Gujarat Exam Practice Agent Backend is starting on http://0.0.0.0:8888
```

Verify the backend is running by opening: [http://localhost:8888/health](http://localhost:8888/health)

---

### Step 2 — Start the Frontend

Open a **second terminal** and serve the frontend folder:

**Option A — Python (recommended, no install needed):**

```powershell
cd "C:\Users\aashu.baria\backup\Aashu_Baria\R&D\Exam\frontend"
python -m http.server 3000
```

**Option B — Node.js (if you have `npx`):**

```powershell
cd "C:\Users\aashu.baria\backup\Aashu_Baria\R&D\Exam\frontend"
npx serve -p 3000
```

**Option C — VS Code / Cursor Live Server extension:**

Right-click `frontend/index.html` → **Open with Live Server**

---

### Step 3 — Open the App

Open your browser and go to:

```
http://localhost:3000
```

The header should show **"Online · 5 exams"** when connected to the backend.

---

## User Guide

### 1. Home Page
- View all supported Gujarat state exams
- Click any exam card to see details and choose a mode

### 2. Exam Simulation (Mock Test)
1. Select an exam → **Exam Simulation**
2. Choose language, difficulty, and question count
   - Use **5 Questions** for quick testing
   - Use **Full Paper** for official-length mock test
3. Click **Start Mock Exam** (AI generates questions — wait 30–90 seconds)
4. Answer questions using the palette to navigate
5. Mark questions for review if needed
6. Submit before timer runs out (auto-submit on timeout)
7. View detailed report card with explanations

### 3. Topic Practice (Drill Mode)
1. Select an exam → **Topic Practice**
2. Choose subject, optional topic, language, difficulty, question count
3. Click **Start Practice**
4. Answer one question at a time
5. Get instant feedback with explanation after each answer
6. Track your streak and running score
7. End session anytime to see summary

---

## Project Structure

```
frontend/
├── index.html              # Main HTML shell
├── README.md               # This file
├── css/
│   ├── variables.css       # Design tokens (colors, spacing, typography)
│   ├── base.css            # Reset, layout utilities
│   ├── components.css      # Buttons, cards, forms, exam UI
│   └── pages.css           # Page-specific styles (hero, report, setup)
└── js/
    ├── config.js           # API URL, app settings
    ├── api.js              # Backend API client
    ├── storage.js          # localStorage helpers
    ├── utils.js            # UI helpers (toast, modal, loading)
    ├── router.js           # Hash-based SPA router
    ├── app.js              # App bootstrap
    └── pages/
        ├── home.js                 # Exam listing
        ├── exam-detail.js          # Exam info & mode selection
        ├── simulation-setup.js     # Mock exam configuration
        ├── simulation-exam.js      # Timed exam interface
        ├── simulation-report.js    # Report card
        ├── practice-setup.js       # Topic drill configuration
        ├── practice-exam.js        # Practice question interface
        └── practice-summary.js     # Practice session summary
```

---

## Configuration

### Change Backend URL

If your backend runs on a different host/port, open the browser console and run:

```javascript
setApiBaseUrl('http://your-host:8888');
location.reload();
```

Or edit `js/config.js` and change the default `API_BASE_URL`.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Header shows **"Backend Offline"** | Ensure `python index.py` is running in the project root |
| CORS errors in console | Backend already allows all origins; use `http://localhost:3000` not `file://` |
| Questions take long to load | Normal — AI generation takes 30–90 seconds; use 5-question quick test |
| "Session not found" error | Start a new exam from setup; sessions are stored in browser localStorage |
| Blank page | Check browser console (F12) for JS errors; ensure all script files load |
| Gujarati text not displaying | Use a browser with Unicode/Gujarati font support (Chrome/Edge recommended) |

---

## API Endpoints Used

| Method | Endpoint | Used In |
|--------|----------|---------|
| GET | `/health` | Header status check |
| GET | `/api/v1/blueprints` | Home page, exam listing |
| GET | `/api/v1/blueprints/{exam_id}` | Exam detail, syllabus |
| GET | `/api/v1/blueprints/{exam_id}/topics` | Practice setup |
| POST | `/api/v1/exam/simulation/start` | Start mock exam |
| POST | `/api/v1/exam/simulation/save-answer` | Auto-save during exam |
| POST | `/api/v1/exam/simulation/submit` | Submit exam |
| GET | `/api/v1/exam/simulation/{session_id}/report` | Report card |
| POST | `/api/v1/exam/practice/start` | Start practice |
| POST | `/api/v1/exam/practice/submit-answer` | Submit practice answer |
| POST | `/api/v1/exam/practice/end` | End practice session |

Full API docs: [http://localhost:8888/docs](http://localhost:8888/docs)

---

## Tech Stack

- **HTML5** — Semantic markup, accessibility
- **CSS3** — Custom properties, Grid, Flexbox, responsive design
- **Vanilla JavaScript (ES6+)** — Modules via script tags, hash router, fetch API
- **localStorage** — User ID, theme, session persistence
- **No frameworks** — Zero dependencies, no build step

---

## License

Part of the Gujarat Exam Practice Agent project.
