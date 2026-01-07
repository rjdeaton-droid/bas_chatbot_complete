"""
Memphis BAS Student Self-Service Portal with CITC Course Mapping
Enhanced with Tennessee Labor Market Data and Transfer Credit Analysis
"""

from flask import Flask, render_template, jsonify, request, session, redirect, url_for, send_from_directory
from flask_cors import CORS
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import sqlite3
import json
import asyncio
import secrets
import os
from functools import wraps
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum

# ========== Data Models ==========

class Concentration(Enum):
    CONSTRUCTION = "Construction Leadership"
    AI = "Applied AI"
    MANUFACTURING = "Manufacturing Supervision"
    IT = "Information Technology"

class DataSource(Enum):
    THEC_SUPPLY_DEMAND = "THEC Supply and Demand Report"
    TN_WORKS = "Tennessee Works Initiative"
    ONET_BRIGHT = "O*NET Bright Outlook"
    JOBSEQ = "JobsEQ Analytics"
    LIVING_WAGE = "MIT Living Wage Calculator"
    BLS = "Bureau of Labor Statistics"

@dataclass
class Student:
    student_id: str
    name: str
    email: str
    concentration: str
    associate_degree: str
    associate_institution: str
    work_schedule: str
    target_graduation: str
    gpa: float
    credits_completed: int
    military: bool = False
    employer_partnership: Optional[str] = None

# ========== CITC to BAS Course Mapping ==========

class CITCCourseMappingKB:
    """Knowledge base for mapping CITC AAS courses to BAS programs"""
    
    def __init__(self):
        # CITC AAS Courses from Southwest Tennessee Community College
        self.citc_courses = {
            # First Year - Fall
            "CITC 1301": {
                "name": "Introduction to Programming",
                "credits": 3,
                "description": "Program Development Cycle, structure techniques, planning tools, variables, control structures, methods, arrays",
                "skills": ["programming fundamentals", "pseudocode", "flowcharts", "problem solving"],
                "language": "Java/Python concepts"
            },
            "CITC 1302": {
                "name": "Object-Oriented Programming",
                "credits": 3,
                "description": "Object-oriented programming concepts and implementation",
                "skills": ["OOP", "classes", "inheritance", "polymorphism"],
                "prerequisite": "CITC 1301"
            },
            "CITC 1303": {
                "name": "Introduction to Database",
                "credits": 3,
                "description": "Database fundamentals using industry RDBMS",
                "skills": ["SQL", "database design", "CRUD operations"]
            },
            "CITC 1308": {
                "name": "Introduction to Networking",
                "credits": 3,
                "description": "Network fundamentals, protocols, topologies",
                "skills": ["networking basics", "TCP/IP", "OSI model"]
            },
            "CITC 1310": {
                "name": "PC Hardware Maintenance",
                "credits": 3,
                "description": "Computer hardware components, troubleshooting, maintenance",
                "skills": ["hardware", "troubleshooting", "A+ prep"]
            },
            "CITC 1311": {
                "name": "Operating System Concepts",
                "credits": 3,
                "description": "Operating system fundamentals, Windows administration",
                "skills": ["OS concepts", "Windows admin", "file systems"]
            },
            "CITC 1323": {
                "name": "Introduction to Routing/Switching",
                "credits": 3,
                "description": "Cisco routing and switching fundamentals (CCNA track)",
                "skills": ["routing", "switching", "Cisco IOS", "CCNA prep"],
                "certification": "CCNA"
            },
            "CITC 1324": {
                "name": "Routing/Switching II",
                "credits": 3,
                "description": "Advanced routing and switching concepts",
                "skills": ["advanced routing", "VLANs", "STP"],
                "prerequisite": "CITC 1323",
                "certification": "CCNA"
            },
            "CITC 1330": {
                "name": "Introduction to Cyber Defense",
                "credits": 3,
                "description": "Cybersecurity fundamentals and defense strategies",
                "skills": ["security fundamentals", "cyber defense", "threat analysis"]
            },
            "CITC 1332": {
                "name": "Linux Essentials",
                "credits": 3,
                "description": "Linux shell commands, vi editor, file management, permissions",
                "skills": ["Linux", "shell scripting", "command line"],
                "certification": "LPI Linux Essentials"
            },
            "CITC 1351": {
                "name": "Internet Security",
                "credits": 3,
                "description": "Internet security concepts and implementation",
                "skills": ["web security", "firewalls", "encryption"]
            },
            "CITC 2320": {
                "name": "Network Security",
                "credits": 3,
                "description": "Advanced network security concepts",
                "skills": ["network security", "IDS/IPS", "VPN"],
                "prerequisite": "CITC 1323"
            },
            "CITC 2326": {
                "name": "Network Security II",
                "credits": 3,
                "description": "Advanced network security implementation",
                "skills": ["advanced security", "penetration testing"],
                "prerequisite": "CITC 2320"
            },
            "CITC 2335": {
                "name": "System Analysis and Design",
                "credits": 3,
                "description": "Systems development lifecycle, requirements analysis",
                "skills": ["SDLC", "requirements gathering", "system design"]
            },
            "CITC 2340": {
                "name": "Advanced Database Concepts & Programming",
                "credits": 3,
                "description": "Advanced SQL, stored procedures, triggers, security",
                "skills": ["advanced SQL", "stored procedures", "database security"],
                "prerequisite": "CITC 1301 AND CITC 1303",
                "certification": "MOS Access Expert"
            },
            "CITC 2351": {
                "name": "CISCO Network Security",
                "credits": 3,
                "description": "Cisco security appliances and implementation",
                "skills": ["Cisco security", "ASA", "firewall config"],
                "certification": "CCNA Security"
            },
            "CITC 2355": {
                "name": "Advanced Scripting",
                "credits": 3,
                "description": "Advanced scripting for automation",
                "skills": ["PowerShell", "automation", "scripting"]
            },
            "CITC 2356": {
                "name": "Python Programming",
                "credits": 3,
                "description": "Python programming fundamentals",
                "skills": ["Python", "scripting", "automation"]
            },
            "CITC 2374": {
                "name": "Network Communication Security and Authentication",
                "credits": 3,
                "description": "Network authentication, authorization, confidentiality",
                "skills": ["authentication", "authorization", "network security"],
                "prerequisite": "CITC 1323"
            },
            "INFS 1010": {
                "name": "Computer Applications",
                "credits": 3,
                "description": "Introduction to computer applications, word processing, spreadsheets",
                "skills": ["MS Office", "productivity tools", "computer literacy"]
            }
        }
        
        # BAS Program Courses at University of Memphis
        self.bas_courses = {
            # Core BAS Courses
            "TECH 1010": {
                "name": "Computer Applications in Technology",
                "credits": 3,
                "description": "Introduction to computer applications, file management, AI tools, Microsoft Copilot",
                "skills": ["MS Office", "AI tools", "Copilot", "productivity"],
                "level": "core"
            },
            "TECH 1211": {
                "name": "Introduction to Python Programming",
                "credits": 3,
                "description": "Basic Python programming with focus on AI applications, NumPy, Pandas",
                "skills": ["Python", "NumPy", "Pandas", "data analysis"],
                "prerequisite": "TECH 1010",
                "level": "core"
            },
            "TECH 2251": {
                "name": "Advanced Programming Technology",
                "credits": 3,
                "description": "Advanced Python OOP, data structures, algorithms, API integration",
                "skills": ["OOP", "data structures", "algorithms", "APIs", "AI integration"],
                "prerequisite": "TECH 1211",
                "level": "core"
            },
            "TECH 2261": {
                "name": "Data Structures",
                "credits": 3,
                "description": "Advanced data structures implementation",
                "skills": ["data structures", "algorithms", "complexity analysis"],
                "prerequisite": "TECH 2251",
                "level": "core"
            },
            "TECH 3440": {
                "name": "Project Planning and Cost Evaluation",
                "credits": 3,
                "description": "Project management principles and cost estimation",
                "skills": ["project management", "budgeting", "planning"],
                "level": "core"
            },
            "TECH 3701": {
                "name": "Data Foundation & Visualization",
                "credits": 3,
                "description": "Data fundamentals and visualization techniques",
                "skills": ["data visualization", "analytics", "dashboards"],
                "level": "AI concentration"
            },
            "TECH 3711": {
                "name": "Applied Machine Learning Tools",
                "credits": 3,
                "description": "Practical ML tools and applications",
                "skills": ["ML tools", "model training", "evaluation"],
                "level": "AI concentration"
            },
            "TECH 3712": {
                "name": "Automation Scripting with AI",
                "credits": 3,
                "description": "Automating workflows with Python and AI APIs",
                "skills": ["automation", "scripting", "AI APIs", "workflows"],
                "level": "AI concentration"
            },
            "TECH 4262": {
                "name": "Modern Programming",
                "credits": 3,
                "description": "Contemporary programming paradigms and frameworks",
                "skills": ["modern frameworks", "web development", "APIs"],
                "level": "IT concentration"
            },
            "TECH 4460": {
                "name": "Supervision",
                "credits": 3,
                "description": "Supervisory principles and leadership",
                "skills": ["leadership", "supervision", "management"],
                "level": "core"
            },
            "TECH 4472": {
                "name": "Safety",
                "credits": 3,
                "description": "Workplace safety and compliance",
                "skills": ["safety", "OSHA", "compliance"],
                "level": "core"
            },
            "TECH 4480": {
                "name": "Quality",
                "credits": 3,
                "description": "Quality management principles",
                "skills": ["quality management", "continuous improvement"],
                "level": "core"
            },
            "TECH 4490": {
                "name": "Process Improvement",
                "credits": 3,
                "description": "Process analysis and improvement methodologies",
                "skills": ["lean", "six sigma", "process improvement"],
                "level": "core"
            },
            "TECH 4711": {
                "name": "Cloud & AI Platforms",
                "credits": 3,
                "description": "Azure cloud services and AI platform integration",
                "skills": ["Azure", "cloud computing", "AI services"],
                "level": "AI concentration"
            },
            "TECH 4712": {
                "name": "Data Engineering",
                "credits": 3,
                "description": "Data pipelines, ETL, dbt, Airflow",
                "skills": ["data pipelines", "ETL", "dbt", "Airflow"],
                "level": "AI concentration"
            },
            "TECH 4713": {
                "name": "MLOps",
                "credits": 3,
                "description": "ML operations and deployment",
                "skills": ["MLOps", "deployment", "CI/CD for ML"],
                "level": "AI concentration"
            },
            "TECH 4714": {
                "name": "Introduction to DevOps",
                "credits": 3,
                "description": "DevOps principles and practices",
                "skills": ["DevOps", "CI/CD", "GitHub Actions"],
                "level": "IT concentration"
            },
            "CSCI 3222": {
                "name": "Database Management System",
                "credits": 3,
                "description": "Database design, SQL, database administration",
                "skills": ["SQL", "database design", "administration"],
                "level": "IT concentration"
            },
            "CSCI 4017": {
                "name": "Information Assurance",
                "credits": 3,
                "description": "Information security and assurance",
                "skills": ["security", "information assurance", "risk management"],
                "level": "IT concentration"
            },
            "INFS 3700": {
                "name": "Systems Analysis and Design",
                "credits": 3,
                "description": "System development methodologies",
                "skills": ["SDLC", "UML", "requirements analysis"],
                "level": "IT concentration"
            },
            "PTMA 3020": {
                "name": "Managing Information Technology",
                "credits": 3,
                "description": "IT management and strategy",
                "skills": ["IT management", "strategy", "governance"],
                "level": "IT concentration"
            }
        }
        
        # Course Mappings: CITC -> BAS with overlap percentages
        self.course_mappings = {
            # Computer Applications / Foundations
            "INFS 1010": {
                "maps_to": "TECH 1010",
                "overlap_percentage": 75,
                "transfer_recommendation": "Direct Transfer",
                "gap_analysis": "BAS adds AI tools (Copilot) focus not in CITC",
                "credit_granted": 3
            },
            
            # Programming Courses
            "CITC 1301": {
                "maps_to": "TECH 1211",
                "overlap_percentage": 65,
                "transfer_recommendation": "Partial - Bridge Recommended",
                "gap_analysis": "CITC uses Java concepts; BAS uses Python. Core programming logic transfers, language syntax differs",
                "credit_granted": 0,
                "bridge_needed": "Python syntax transition module"
            },
            "CITC 2356": {
                "maps_to": "TECH 1211",
                "overlap_percentage": 85,
                "transfer_recommendation": "Direct Transfer",
                "gap_analysis": "Strong overlap in Python fundamentals. BAS adds NumPy/Pandas emphasis",
                "credit_granted": 3
            },
            "CITC 1302": {
                "maps_to": "TECH 2251",
                "overlap_percentage": 60,
                "transfer_recommendation": "Partial - Bridge Recommended",
                "gap_analysis": "OOP concepts transfer, but BAS uses Python OOP and includes API/AI integration",
                "credit_granted": 0,
                "bridge_needed": "Python OOP and API integration module"
            },
            
            # Database Courses
            "CITC 1303": {
                "maps_to": "CSCI 3222",
                "overlap_percentage": 70,
                "transfer_recommendation": "Direct Transfer with Supplement",
                "gap_analysis": "Core SQL transfers; BAS has more emphasis on design patterns and normalization",
                "credit_granted": 3
            },
            "CITC 2340": {
                "maps_to": "CSCI 3222",
                "overlap_percentage": 80,
                "transfer_recommendation": "Direct Transfer",
                "gap_analysis": "Strong overlap in advanced SQL concepts",
                "credit_granted": 3
            },
            
            # Networking Courses
            "CITC 1308": {
                "maps_to": "TECH 3215",
                "overlap_percentage": 70,
                "transfer_recommendation": "Direct Transfer",
                "gap_analysis": "Core networking concepts align well",
                "credit_granted": 3
            },
            "CITC 1323": {
                "maps_to": "TECH 3215",
                "overlap_percentage": 85,
                "transfer_recommendation": "Direct Transfer",
                "gap_analysis": "Cisco curriculum exceeds BAS networking requirements",
                "credit_granted": 3,
                "additional_value": "CCNA prep provides extra certification value"
            },
            
            # Security Courses
            "CITC 1330": {
                "maps_to": "CSCI 4017",
                "overlap_percentage": 65,
                "transfer_recommendation": "Partial - Supplement Needed",
                "gap_analysis": "CITC is intro-level; BAS course is more advanced",
                "credit_granted": 0,
                "bridge_needed": "Advanced security concepts module"
            },
            "CITC 2320": {
                "maps_to": "CSCI 4017",
                "overlap_percentage": 75,
                "transfer_recommendation": "Direct Transfer",
                "gap_analysis": "Good coverage of network security concepts",
                "credit_granted": 3
            },
            
            # Systems Analysis
            "CITC 2335": {
                "maps_to": "INFS 3700",
                "overlap_percentage": 80,
                "transfer_recommendation": "Direct Transfer",
                "gap_analysis": "SDLC and requirements analysis align well",
                "credit_granted": 3
            },
            
            # Linux/OS
            "CITC 1332": {
                "maps_to": "TECH 4272",
                "overlap_percentage": 60,
                "transfer_recommendation": "Partial",
                "gap_analysis": "CITC covers Linux essentials; BAS OS course is broader",
                "credit_granted": 0,
                "bridge_needed": "Advanced OS concepts"
            },
            "CITC 1311": {
                "maps_to": "TECH 4272",
                "overlap_percentage": 55,
                "transfer_recommendation": "Partial",
                "gap_analysis": "Windows focus in CITC; BAS includes multiple OS",
                "credit_granted": 0
            },
            
            # Scripting/Automation
            "CITC 2355": {
                "maps_to": "TECH 3712",
                "overlap_percentage": 50,
                "transfer_recommendation": "Partial - Significant Gaps",
                "gap_analysis": "CITC focuses on PowerShell; BAS uses Python with AI integration",
                "credit_granted": 0,
                "bridge_needed": "Python automation and AI API integration"
            }
        }
        
        # Concentration-specific pathway recommendations
        self.concentration_pathways = {
            "Information Technology": {
                "ideal_citc_courses": ["CITC 1323", "CITC 1324", "CITC 2320", "CITC 2335", "CITC 1303"],
                "estimated_transfer_credits": 45,
                "recommended_bridge": ["Python basics", "Cloud fundamentals"],
                "timeline": "2-2.5 years to BAS completion",
                "career_alignment": ["Network Administrator", "Systems Administrator", "IT Manager"]
            },
            "Applied AI": {
                "ideal_citc_courses": ["CITC 2356", "CITC 1303", "CITC 2340", "CITC 2335"],
                "estimated_transfer_credits": 40,
                "recommended_bridge": ["Advanced Python", "Data science libraries", "ML fundamentals"],
                "timeline": "2.5 years to BAS completion",
                "career_alignment": ["AI Developer", "Data Engineer", "ML Engineer"]
            },
            "Construction Leadership": {
                "ideal_citc_courses": ["INFS 1010", "CITC 2335"],
                "estimated_transfer_credits": 35,
                "recommended_bridge": ["Construction management fundamentals"],
                "timeline": "2.5-3 years to BAS completion",
                "career_alignment": ["Construction Manager", "Project Manager"]
            },
            "Manufacturing Supervision": {
                "ideal_citc_courses": ["INFS 1010", "CITC 2335", "CITC 1303"],
                "estimated_transfer_credits": 38,
                "recommended_bridge": ["Manufacturing processes", "Lean/Six Sigma basics"],
                "timeline": "2.5 years to BAS completion",
                "career_alignment": ["Production Supervisor", "Quality Manager"]
            }
        }
    
    def get_course_mapping(self, citc_course: str) -> Dict:
        """Get mapping information for a CITC course"""
        if citc_course in self.course_mappings:
            mapping = self.course_mappings[citc_course]
            citc_info = self.citc_courses.get(citc_course, {})
            bas_code = mapping.get("maps_to", "")
            bas_info = self.bas_courses.get(bas_code, {})
            
            return {
                "citc_course": citc_course,
                "citc_name": citc_info.get("name", ""),
                "citc_credits": citc_info.get("credits", 0),
                "citc_skills": citc_info.get("skills", []),
                "bas_course": bas_code,
                "bas_name": bas_info.get("name", ""),
                "bas_credits": bas_info.get("credits", 0),
                "bas_skills": bas_info.get("skills", []),
                "overlap_percentage": mapping.get("overlap_percentage", 0),
                "transfer_recommendation": mapping.get("transfer_recommendation", "Review Needed"),
                "gap_analysis": mapping.get("gap_analysis", ""),
                "credit_granted": mapping.get("credit_granted", 0),
                "bridge_needed": mapping.get("bridge_needed", None)
            }
        return None
    
    def evaluate_transcript(self, completed_courses: List[str], target_concentration: str) -> Dict:
        """Evaluate a student's CITC transcript for BAS transfer"""
        total_citc_credits = 0
        transferable_credits = 0
        course_evaluations = []
        skills_acquired = set()
        gaps_identified = []
        bridges_needed = []
        
        for course in completed_courses:
            if course in self.citc_courses:
                citc_info = self.citc_courses[course]
                total_citc_credits += citc_info.get("credits", 0)
                skills_acquired.update(citc_info.get("skills", []))
                
                mapping = self.get_course_mapping(course)
                if mapping:
                    course_evaluations.append(mapping)
                    transferable_credits += mapping.get("credit_granted", 0)
                    
                    if mapping.get("bridge_needed"):
                        bridges_needed.append({
                            "course": course,
                            "bridge": mapping["bridge_needed"]
                        })
                    
                    if mapping.get("overlap_percentage", 0) < 70:
                        gaps_identified.append({
                            "citc_course": course,
                            "bas_equivalent": mapping.get("bas_course"),
                            "gap": mapping.get("gap_analysis")
                        })
        
        # Get concentration pathway
        pathway = self.concentration_pathways.get(target_concentration, {})
        
        # Calculate transfer efficiency
        transfer_efficiency = (transferable_credits / total_citc_credits * 100) if total_citc_credits > 0 else 0
        
        return {
            "summary": {
                "total_citc_credits": total_citc_credits,
                "transferable_credits": transferable_credits,
                "transfer_efficiency": round(transfer_efficiency, 1),
                "remaining_bas_credits": 120 - transferable_credits,
                "estimated_timeline": pathway.get("timeline", "2-3 years")
            },
            "course_evaluations": course_evaluations,
            "skills_portfolio": list(skills_acquired),
            "gaps_identified": gaps_identified,
            "bridges_needed": bridges_needed,
            "concentration_alignment": {
                "target": target_concentration,
                "ideal_courses": pathway.get("ideal_citc_courses", []),
                "career_alignment": pathway.get("career_alignment", [])
            }
        }
    
    def get_all_mappings(self) -> List[Dict]:
        """Get all course mappings with detailed information"""
        all_mappings = []
        for citc_code in self.citc_courses.keys():
            mapping = self.get_course_mapping(citc_code)
            if mapping:
                all_mappings.append(mapping)
            else:
                # Course with no direct mapping
                citc_info = self.citc_courses[citc_code]
                all_mappings.append({
                    "citc_course": citc_code,
                    "citc_name": citc_info.get("name", ""),
                    "citc_credits": citc_info.get("credits", 0),
                    "citc_skills": citc_info.get("skills", []),
                    "bas_course": "N/A",
                    "bas_name": "No direct equivalent",
                    "overlap_percentage": 0,
                    "transfer_recommendation": "Elective Credit Only",
                    "gap_analysis": "May transfer as general elective",
                    "credit_granted": citc_info.get("credits", 0)
                })
        return all_mappings


# ========== Labor Market Knowledge Base ==========

class TennesseeLaborMarketKB:
    """Tennessee-specific labor market data"""
    
    def __init__(self):
        self.thec_in_demand = {
            "Construction": {
                "11-9021": {
                    "title": "Construction Managers",
                    "annual_openings": 890,
                    "growth_rate": 22.5,
                    "median_wage": 98890,
                    "regions": ["West TN", "Memphis MSA"]
                }
            },
            "Manufacturing": {
                "51-1011": {
                    "title": "First-Line Supervisors of Production Workers",
                    "annual_openings": 2140,
                    "growth_rate": 18.0,
                    "median_wage": 65890,
                    "regions": ["West TN", "Blue Oval City"]
                }
            },
            "Information Technology": {
                "15-1244": {
                    "title": "Network and Computer Systems Administrators",
                    "annual_openings": 450,
                    "growth_rate": 15.0,
                    "median_wage": 91950,
                    "regions": ["Memphis MSA", "Nashville MSA"]
                },
                "15-1252": {
                    "title": "Software Developers",
                    "annual_openings": 1870,
                    "growth_rate": 31.0,
                    "median_wage": 126830,
                    "regions": ["All Tennessee"]
                }
            }
        }
        
        self.onet_bright_outlook = {
            "15-1252": {"category": "Rapid Growth", "growth_percentage": 31.0, "national_openings": 153900},
            "11-9021": {"category": "Numerous Openings", "growth_percentage": 8.0, "national_openings": 89300},
            "51-1011": {"category": "Numerous Openings", "growth_percentage": 5.0, "national_openings": 82000}
        }
        
        self.living_wage_memphis = {
            "single_adult": 21.54,
            "single_parent_1child": 41.67,
            "two_adults_2children": 21.42,
            "minimum_wage": 7.25,
            "poverty_wage": 7.39
        }
        
        self.tn_works_employers = {
            "Advanced Manufacturing": ["Ford Blue Oval City", "Volkswagen", "Nissan"],
            "Healthcare": ["St. Jude", "Methodist Le Bonheur", "Baptist Memorial"],
            "Transportation": ["FedEx", "UPS", "XPO Logistics"],
            "IT": ["Oracle", "HCL Technologies", "AWS"]
        }


# ========== BAS Advisor System ==========

class BASAdvisorSystem:
    """Main advisor system with course mapping and labor market integration"""
    
    def __init__(self):
        self.course_kb = CITCCourseMappingKB()
        self.labor_kb = TennesseeLaborMarketKB()
        self.db = self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database"""
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bas_advisor.db')
        conn = sqlite3.connect(db_path, check_same_thread=False)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                student_id TEXT PRIMARY KEY,
                name TEXT,
                email TEXT,
                concentration TEXT,
                associate_degree TEXT,
                associate_institution TEXT,
                work_schedule TEXT,
                target_graduation TEXT,
                gpa REAL,
                credits_completed INTEGER,
                military BOOLEAN,
                employer_partnership TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS advising_sessions (
                session_id TEXT PRIMARY KEY,
                student_id TEXT,
                timestamp TEXT,
                query TEXT,
                response TEXT
            )
        ''')
        
        conn.commit()
        return conn
    
    def get_course_mappings(self) -> List[Dict]:
        """Get all CITC to BAS course mappings"""
        return self.course_kb.get_all_mappings()
    
    def evaluate_transfer(self, courses: List[str], concentration: str) -> Dict:
        """Evaluate transfer credits for given courses"""
        return self.course_kb.evaluate_transcript(courses, concentration)
    
    def get_career_outlook(self, concentration: str) -> Dict:
        """Get career outlook for a concentration"""
        soc_map = {
            "Construction Leadership": "11-9021",
            "Applied AI": "15-1252",
            "Manufacturing Supervision": "51-1011",
            "Information Technology": "15-1244"
        }
        
        soc_code = soc_map.get(concentration, "15-1244")
        
        # Find career data
        career_data = {}
        for category, occupations in self.labor_kb.thec_in_demand.items():
            if soc_code in occupations:
                career_data = occupations[soc_code]
                break
        
        bright_outlook = self.labor_kb.onet_bright_outlook.get(soc_code, {})
        
        return {
            "concentration": concentration,
            "soc_code": soc_code,
            "title": career_data.get("title", ""),
            "median_salary": career_data.get("median_wage", 0),
            "annual_openings": career_data.get("annual_openings", 0),
            "growth_rate": career_data.get("growth_rate", 0),
            "bright_outlook": bright_outlook.get("category", ""),
            "living_wage_ratio": round(career_data.get("median_wage", 0) / (self.labor_kb.living_wage_memphis["single_adult"] * 2080), 2),
            "regions": career_data.get("regions", [])
        }
    
    async def process_query(self, query: str, concentration: str, student_courses: List[str] = None) -> Dict:
        """Process an advising query"""
        query_lower = query.lower()
        data_sources = []
        
        # Determine query type and respond
        if any(word in query_lower for word in ["transfer", "credit", "mapping", "equivalent"]):
            data_sources.append("CITC Course Mapping Database")
            if student_courses:
                result = self.evaluate_transfer(student_courses, concentration)
            else:
                result = {"mappings": self.get_course_mappings()}
            response = self._format_transfer_response(result)
            
        elif any(word in query_lower for word in ["salary", "job", "career", "outlook", "afford"]):
            data_sources.extend([DataSource.THEC_SUPPLY_DEMAND.value, DataSource.ONET_BRIGHT.value, 
                               DataSource.LIVING_WAGE.value])
            career = self.get_career_outlook(concentration)
            response = self._format_career_response(career)
            
        elif any(word in query_lower for word in ["course", "plan", "schedule", "semester"]):
            data_sources.append("BAS Curriculum Database")
            pathway = self.course_kb.concentration_pathways.get(concentration, {})
            response = self._format_pathway_response(concentration, pathway)
            
        else:
            # Default comprehensive response
            data_sources.extend(["BAS Program Database", DataSource.THEC_SUPPLY_DEMAND.value])
            response = self._format_general_response(concentration)
        
        return {
            "answer": response,
            "data_sources": data_sources,
            "concentration": concentration
        }
    
    def _format_transfer_response(self, result: Dict) -> str:
        if "mappings" in result:
            mappings = result["mappings"]
            response = "📚 **CITC to BAS Course Mapping Summary**\n\n"
            
            # Group by overlap percentage
            high_overlap = [m for m in mappings if m.get("overlap_percentage", 0) >= 70]
            med_overlap = [m for m in mappings if 50 <= m.get("overlap_percentage", 0) < 70]
            low_overlap = [m for m in mappings if 0 < m.get("overlap_percentage", 0) < 50]
            
            if high_overlap:
                response += "**✅ High Transfer Potential (70%+ overlap):**\n"
                for m in high_overlap[:5]:
                    response += f"  • {m['citc_course']} → {m['bas_course']} ({m['overlap_percentage']}%)\n"
            
            if med_overlap:
                response += "\n**📊 Moderate Transfer (50-69% overlap):**\n"
                for m in med_overlap[:5]:
                    response += f"  • {m['citc_course']} → {m['bas_course']} ({m['overlap_percentage']}%)\n"
            
            response += f"\n**Total Courses Evaluated:** {len(mappings)}"
        else:
            summary = result.get("summary", {})
            response = f"""📋 **Transfer Credit Evaluation**

**Credits Summary:**
• Total CITC Credits: {summary.get('total_citc_credits', 0)}
• Transferable Credits: {summary.get('transferable_credits', 0)}
• Transfer Efficiency: {summary.get('transfer_efficiency', 0)}%
• Remaining BAS Credits: {summary.get('remaining_bas_credits', 0)}
• Estimated Timeline: {summary.get('estimated_timeline', 'N/A')}

**Skills Portfolio:** {', '.join(result.get('skills_portfolio', [])[:8])}
"""
        return response
    
    def _format_career_response(self, career: Dict) -> str:
        living_ratio = career.get('living_wage_ratio', 0)
        affordability = "Excellent" if living_ratio >= 2.5 else "Good" if living_ratio >= 1.5 else "Moderate"
        
        return f"""💼 **Career Outlook: {career.get('title', 'N/A')}**

**Compensation:**
• Median Salary: ${career.get('median_salary', 0):,}/year
• Living Wage Ratio: {living_ratio}x ({affordability})

**Market Demand:**
• Annual Openings (TN): {career.get('annual_openings', 0):,}
• Growth Rate: {career.get('growth_rate', 0)}%
• O*NET Status: {career.get('bright_outlook', 'N/A')}

**Top Regions:** {', '.join(career.get('regions', []))}

**Data Sources:** THEC Supply & Demand, O*NET Bright Outlook, MIT Living Wage Calculator
"""
    
    def _format_pathway_response(self, concentration: str, pathway: Dict) -> str:
        return f"""🎯 **{concentration} BAS Pathway**

**Recommended Timeline:** {pathway.get('timeline', '2-3 years')}

**Career Alignment:**
{chr(10).join(f'• {c}' for c in pathway.get('career_alignment', []))}

**Bridge Courses Recommended:**
{chr(10).join(f'• {b}' for b in pathway.get('recommended_bridge', []))}

**Ideal CITC Preparation:**
{chr(10).join(f'• {c}' for c in pathway.get('ideal_citc_courses', []))}
"""
    
    def _format_general_response(self, concentration: str) -> str:
        return f"""🎓 **Welcome to the BAS {concentration} Program**

The Bachelor of Applied Science with a concentration in {concentration} is designed for working professionals who want to advance their careers with a bachelor's degree.

**Key Features:**
• Builds on your associate degree and work experience
• Flexible scheduling for working adults
• Industry-aligned curriculum
• Strong employer partnerships

**Ask me about:**
• Transfer credit evaluation
• Career outlook and salaries
• Course planning
• Specific course mappings

How can I help you today?
"""


# ========== Flask Application ==========

# Get the directory where this script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
app.config['SECRET_KEY'] = secrets.token_hex(32)
app.config['SESSION_TYPE'] = 'filesystem'
CORS(app, supports_credentials=True)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'index'

# Initialize advisor system
advisor = BASAdvisorSystem()

class User:
    def __init__(self, student_id, email, first_name, last_name):
        self.student_id = student_id
        self.email = email
        self.first_name = first_name
        self.last_name = last_name
        self.is_authenticated = True
        self.is_active = True
        self.is_anonymous = False
    
    def get_id(self):
        return self.student_id

@login_manager.user_loader
def load_user(student_id):
    conn = get_auth_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE student_id = ?", (student_id,))
    user_data = cursor.fetchone()
    conn.close()
    if user_data:
        return User(user_data[0], user_data[1], user_data[3], user_data[4])
    return None

def init_auth_db():
    """Initialize authentication database"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'auth.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            student_id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            first_name TEXT,
            last_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def get_auth_db():
    """Get auth database connection"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'auth.db')
    return sqlite3.connect(db_path)

# ========== Routes ==========

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@app.route('/dashboard.html')
def dashboard_html():
    return render_template('dashboard.html')

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    if not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password required'}), 400
    
    conn = get_auth_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (data['email'],))
    user_data = cursor.fetchone()
    conn.close()
    
    if user_data and check_password_hash(user_data[2], data['password']):
        user = User(user_data[0], user_data[1], user_data[3], user_data[4])
        login_user(user)
        return jsonify({
            'message': 'Login successful',
            'student_id': user_data[0],
            'name': f"{user_data[3]} {user_data[4]}"
        }), 200
    
    return jsonify({'error': 'Invalid email or password'}), 401

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    
    conn = get_auth_db()
    cursor = conn.cursor()
    
    try:
        password_hash = generate_password_hash(data['password'])
        cursor.execute('''
            INSERT INTO users (student_id, email, password_hash, first_name, last_name)
            VALUES (?, ?, ?, ?, ?)
        ''', (data['student_id'], data['email'], password_hash, 
              data['first_name'], data['last_name']))
        
        # Create student profile
        advisor_cursor = advisor.db.cursor()
        advisor_cursor.execute('''
            INSERT INTO students VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['student_id'],
            f"{data['first_name']} {data['last_name']}",
            data['email'],
            data.get('concentration', 'Information Technology'),
            data.get('associate_degree', ''),
            data.get('associate_institution', 'Southwest Tennessee Community College'),
            data.get('work_schedule', 'part-time'),
            data.get('target_graduation', '2 years'),
            data.get('gpa', 0.0),
            data.get('credits_completed', 0),
            data.get('military', False),
            data.get('employer_partnership', None)
        ))
        advisor.db.commit()
        conn.commit()
        
        return jsonify({'message': 'Registration successful', 'student_id': data['student_id']}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Student ID or email already exists'}), 400
    finally:
        conn.close()

@app.route('/api/logout', methods=['POST'])
def logout():
    logout_user()
    return jsonify({'message': 'Logout successful'}), 200

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json()
    query = data.get('query', '')
    concentration = data.get('concentration', 'Information Technology')
    courses = data.get('courses', [])
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        response = loop.run_until_complete(
            advisor.process_query(query, concentration, courses)
        )
        return jsonify({
            'success': True,
            'response': response['answer'],
            'data_sources': response['data_sources'],
            'timestamp': datetime.now().isoformat()
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/student/advise', methods=['POST'])
def advise():
    data = request.get_json()
    query = data.get('query', '')
    concentration = data.get('concentration', 'Information Technology')
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        response = loop.run_until_complete(
            advisor.process_query(query, concentration)
        )
        return jsonify({
            'query': query,
            'response': response['answer'],
            'timestamp': datetime.now().isoformat()
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/course-mappings', methods=['GET'])
def get_course_mappings():
    """Get all CITC to BAS course mappings"""
    mappings = advisor.get_course_mappings()
    return jsonify({
        'success': True,
        'total_courses': len(mappings),
        'mappings': mappings
    }), 200

@app.route('/api/evaluate-transfer', methods=['POST'])
def evaluate_transfer():
    """Evaluate transfer credits for a list of courses"""
    data = request.get_json()
    courses = data.get('courses', [])
    concentration = data.get('concentration', 'Information Technology')
    
    evaluation = advisor.evaluate_transfer(courses, concentration)
    return jsonify({
        'success': True,
        'evaluation': evaluation
    }), 200

@app.route('/api/career-outlook/<concentration>', methods=['GET'])
def get_career_outlook(concentration):
    """Get career outlook for a concentration"""
    outlook = advisor.get_career_outlook(concentration)
    return jsonify({
        'success': True,
        'outlook': outlook
    }), 200

@app.route('/api/concentrations', methods=['GET'])
def get_concentrations():
    return jsonify([
        {'value': 'Construction Leadership', 'label': 'Construction Leadership'},
        {'value': 'Applied AI', 'label': 'Applied AI'},
        {'value': 'Manufacturing Supervision', 'label': 'Manufacturing Supervision'},
        {'value': 'Information Technology', 'label': 'Information Technology'}
    ]), 200

@app.route('/api/student/profile', methods=['GET'])
def get_profile():
    # Return demo profile for non-authenticated access
    return jsonify({
        'student_id': 'M00001',
        'name': 'Demo Student',
        'email': 'demo@memphis.edu',
        'concentration': 'Information Technology',
        'associate_degree': 'Computer Information Technology',
        'associate_institution': 'Southwest Tennessee Community College',
        'gpa': 3.5
    }), 200

@app.route('/api/student/analysis', methods=['GET'])
def get_analysis():
    # Demo analysis
    return jsonify({
        'transfer_credits': {'credit_hours': 45, 'transferred_courses': ['CITC 1301', 'CITC 1303', 'CITC 1323']},
        'remaining_requirements': {'total_credit_hours': 75, 'core_courses': ['TECH 4460', 'TECH 4472'], 
                                   'concentration_courses': ['TECH 4711', 'TECH 4712'], 'general_education_hours': 12},
        'career_alignment': {
            'job_titles': ['Network Administrator', 'Systems Administrator', 'IT Manager'],
            'median_salary': '$91,950',
            'growth_rate': '15%',
            'local_employers': ['FedEx', 'St. Jude', 'Methodist Le Bonheur']
        }
    }), 200

@app.route('/api/student/schedule', methods=['GET'])
def get_schedule():
    return jsonify({
        'schedule': [
            {'semester': 'Fall 2025', 'total_credits': 12, 'courses': [
                {'code': 'TECH 1010', 'name': 'Computer Applications in Technology', 'credits': 3},
                {'code': 'TECH 1211', 'name': 'Introduction to Python', 'credits': 3},
                {'code': 'TECH 3440', 'name': 'Project Planning', 'credits': 3},
                {'code': 'ENGL 1010', 'name': 'English Composition', 'credits': 3}
            ], 'notes': 'Foundation semester'},
            {'semester': 'Spring 2026', 'total_credits': 12, 'courses': [
                {'code': 'TECH 2251', 'name': 'Advanced Programming', 'credits': 3},
                {'code': 'TECH 4460', 'name': 'Supervision', 'credits': 3},
                {'code': 'CSCI 3222', 'name': 'Database Management', 'credits': 3},
                {'code': 'COMM 2381', 'name': 'Business Communication', 'credits': 3}
            ], 'notes': 'Core concentration courses'}
        ]
    }), 200

@app.route('/api/student/progress', methods=['GET'])
def get_progress():
    return jsonify({
        'total_required': 120,
        'credits_completed': 45,
        'transfer_credits': 45,
        'total_earned': 45,
        'remaining': 75,
        'percentage': 37.5,
        'gpa': 3.5
    }), 200

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

# ========== Main ==========

if __name__ == '__main__':
    init_auth_db()
    
    # Create demo user
    conn = get_auth_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", ('demo@memphis.edu',))
    if not cursor.fetchone():
        password_hash = generate_password_hash('demo123')
        cursor.execute('''
            INSERT INTO users (student_id, email, password_hash, first_name, last_name)
            VALUES (?, ?, ?, ?, ?)
        ''', ('M00001', 'demo@memphis.edu', password_hash, 'Demo', 'Student'))
        
        advisor_cursor = advisor.db.cursor()
        advisor_cursor.execute('''
            INSERT OR REPLACE INTO students VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('M00001', 'Demo Student', 'demo@memphis.edu', 
              'Information Technology', 'Computer Information Technology',
              'Southwest Tennessee Community College', 'part-time',
              '2 years', 3.5, 45, False, 'FedEx'))
        advisor.db.commit()
        conn.commit()
        print("\n✅ Demo account created:")
        print("   Email: demo@memphis.edu")
        print("   Password: demo123\n")
    conn.close()
    
    print("🚀 BAS Student Advisor Portal")
    print("📊 Data Sources: THEC, O*NET, JobsEQ, MIT Living Wage, TN Works")
    print("📚 CITC to BAS Course Mapping Enabled")
    print("\nStarting server on http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)
