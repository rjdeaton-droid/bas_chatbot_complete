# BAS Student Advisor Portal

## CITC to BAS Course Mapping & Career Advising System

This application provides an AI-powered academic advising portal for students transferring from Southwest Tennessee Community College's Computer Information Technology (CITC) AAS program to the University of Memphis BAS programs.

## Features

- **Course Mapping**: Detailed equivalency analysis between CITC and BAS courses
- **Transfer Credit Evaluation**: Automatic calculation of transferable credits
- **Career Outlook**: Tennessee-specific labor market data integration
- **AI Advising Chat**: Interactive Q&A about programs, careers, and pathways
- **Multiple Concentrations**: Support for IT, Applied AI, Construction Leadership, and Manufacturing Supervision

## Data Sources Integrated

- THEC Supply and Demand Report (2023-2025)
- O*NET Bright Outlook
- JobsEQ Analytics
- MIT Living Wage Calculator (Memphis MSA)
- TN Works Priority Sectors

## Installation

### Requirements

```bash
pip install flask flask-cors flask-login werkzeug
```

### Running the Application

```bash
cd bas_advisor_package
python bas_advisor_app.py
```

The server will start at: **http://localhost:5000**

## Demo Account

- **Email**: demo@memphis.edu
- **Password**: demo123

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Login/Registration page |
| `/dashboard` | GET | Student dashboard |
| `/api/login` | POST | User authentication |
| `/api/register` | POST | New user registration |
| `/api/chat` | POST | AI advising chat |
| `/api/course-mappings` | GET | Get all CITC→BAS mappings |
| `/api/evaluate-transfer` | POST | Evaluate transfer credits |
| `/api/career-outlook/<concentration>` | GET | Career data by concentration |
| `/api/concentrations` | GET | List available concentrations |

## File Structure

```
bas_advisor_package/
├── bas_advisor_app.py          # Main Flask application
├── templates/
│   ├── index.html              # Login/registration page
│   └── dashboard.html          # Student dashboard
├── static/
│   ├── css/
│   └── js/
├── CITC_to_BAS_Course_Mapping.xlsx   # Detailed mapping spreadsheet
├── CITC_BAS_Mapping_Summary.html     # Visual summary for presentations
└── README.md
```

## Course Mapping Summary

| Metric | Value |
|--------|-------|
| CITC Courses Mapped | 20 |
| Average Overlap | 69% |
| Direct Transfers | 11 courses |
| Max Transfer Credits | 45 |
| Time to BAS | 2-2.5 years |

### Highest Overlap Courses

| CITC Course | BAS Equivalent | Overlap |
|-------------|----------------|---------|
| CITC 2356 (Python) | TECH 1211 | 85% |
| CITC 1323 (Routing/Switching) | TECH 3215 | 85% |
| CITC 2340 (Adv Database) | CSCI 3222 | 80% |
| CITC 2335 (System Analysis) | INFS 3700 | 80% |

## Concentration Pathways

### Information Technology
- **Best CITC Courses**: CITC 1323, 1324, 2320, 2335, 1303
- **Transfer Credits**: ~45
- **Timeline**: 2-2.5 years
- **Careers**: Network Admin ($91,950), Systems Admin, IT Manager

### Applied AI
- **Best CITC Courses**: CITC 2356, 1303, 2340, 2335
- **Transfer Credits**: ~40
- **Timeline**: 2.5 years
- **Careers**: AI Developer ($126,830), Data Engineer, ML Engineer

## For Leadership Demos

Open `CITC_BAS_Mapping_Summary.html` in a browser for an interactive visual presentation with charts showing:
- Course overlap distribution
- Salary comparisons by concentration
- Key course mappings
- Gap analysis summary

## Support

University of Memphis  
Herff College of Engineering  
Engineering Technology Department
