# 💳 Salary Insight BD

> **Empowering the Bangladesh Job Market through Transparency.**

**Salary Insight BD** is a premium, data-driven platform designed to bring salary transparency to the workforce in Bangladesh. By allowing users to browse, search, and anonymously report salaries, we empower employees with the knowledge they need to negotiate better and understand their market value.

---

## ✨ Key Features

### 🔍 Smart Salary Search
Find exactly what you're looking for with advanced filters:
- **Company-wise**: Search for specific companies (e.g., Grameenphone, Pathao, bKash).
- **Role-based**: Filter by job titles with fuzzy search support.
- **Experience Levels**: Tailored categories from Entry-level to Senior Management.
- **Location-specific**: Discover pay scales across different cities in Bangladesh.

### 🤖 AI Career Assistant
Powered by **OpenAI GPT-3.5**, our built-in career assistant provides:
- **Salary Estimates**: Personalised pay range predictions based on current database trends.
- **Negotiation Tips**: Expert advice on how to ask for a raise.
- **Career Guidance**: Insights into trending roles and required skills in the local market.

### 🛡️ Anonymous & Secure Reporting
- **Privacy First**: Submit your salary details without revealing your identity.
- **Verification System**: Automated checks to ensure data accuracy and prevent spam.
- **Moderation**: High-entropy data is flagged for review to maintain platform integrity.

### 📊 Visual Analytics
- **Dynamic Charts**: Interactive salary distribution graphs.
- **Company Stats**: Average, median, and range statistics for every verified company.
- **Trending Roles**: Real-time insights into which jobs are currently most active.

### 🚀 Modern Web Performance
- **HTMX Integration**: Seamless, lightning-fast interactions without full page reloads.
- **SEO Optimized**: Fully optimized for Google search with custom meta tags and sitemaps.
- **Responsive Design**: A premium UI that looks stunning on mobile, tablet, and desktop.

---

## 🛠️ Technology Stack

- **Backend**: Python / [Django](https://www.djangoproject.com/)
- **Frontend**: [HTMX](https://htmx.org/) & [Tailwind CSS](https://tailwindcss.com/)
- **Database**: SQLite (Development) / PostgreSQL (Production)
- **AI Engine**: [OpenAI API](https://openai.com/)
- **Caching**: Redis / LocMem
- **Styling**: Crispy Forms with Bootstrap 5 support

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Virtual Environment tool (`venv`)
- OpenAI API Key

### Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd b_qJny8t4cazx-1772230979721/backend
   ```

2. **Set up Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Configuration**:
   Create a `.env` file in the `backend/` directory:
   ```env
   SECRET_KEY=your-secret-key
   DEBUG=True
   OPENAI_API_KEY=your-openai-api-key
   DATABASE_URL=sqlite:///db.sqlite3
   ```

5. **Run Migrations**:
   ```bash
   python manage.py migrate
   ```

6. **Start the Server**:
   ```bash
   python manage.py runserver
   ```

Navigate to `http://127.0.0.1:8000` to see the application in action.

---

## 📂 Project Structure

```text
backend/
├── apps/
│   ├── salaries/    # Core logic, reports, and AI integration
│   ├── companies/   # Company profiles and ad management
│   ├── users/       # Custom user model and authentication
│   └── seo/         # SEO metadata and sitemaps
├── config/          # Project settings and URL routing
├── templates/       # HTML templates with HTMX partials
└── static/          # CSS, JS, and Media assets
```

---

## 👤 Author

Developed with ❤️ by **Sajib Uddin**.

*Passionate about building impactful tools for the Bangladeshi community.*

---

## 📄 License & Terms
This project is for informational purposes. Please refer to our [Privacy Policy](file:///Users/night/Desktop/Sajib%20Uddin/sajib%20personal/b_qJny8t4cazx-1772230979721/backend/templates/salary/privacy.html) and [Terms of Service](file:///Users/night/Desktop/Sajib%20Uddin/sajib%20personal/b_qJny8t4cazx-1772230979721/backend/templates/salary/terms.html) for more details.

© 2026 Salary Insight BD. All rights reserved.
