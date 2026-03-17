"""
app.py – Flask application entry point with session-based login and intelligent map rendering.
Credentials: admin / admin
"""

from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_cors import CORS
from routes.api import api_bp
from routes.map_api import map_bp
import functools
import google.generativeai as genai
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure Gemini AI
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Configuration - define these if not in config.py
FLASK_PORT = 5000
FLASK_DEBUG = True

app = Flask(__name__)
app.secret_key = "codex-alternus-secret-2024"
CORS(app)

# ── Auth ─────────────────────────────────────────────────────────
VALID_USERS = {"admin": "admin"}

def login_required(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        if VALID_USERS.get(username) == password:
            session["logged_in"] = True
            session["username"] = username
            return redirect(url_for("index"))
        error = "Invalid username or password."
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ── Intelligent Map Analysis Route (SINGLE DEFINITION) ──────────────────
@app.route("/analyze-prompt", methods=["POST"])
@login_required
def analyze_prompt():
    """
    Analyze user prompt to determine which map to display
    """
    try:
        data = request.json
        prompt = data.get('prompt', '').lower()
        current_map = data.get('current_map', 'world')
        
        # Get API key from request header or session
        api_key = request.headers.get('X-API-Key') or session.get('gemini_api_key') or GEMINI_API_KEY
        
        # If we have an API key, use Gemini for analysis
        if api_key:
            try:
                # Configure Gemini with the available key
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel('gemini-1.5-pro')
                
                # Use Gemini to analyze the prompt
                analysis_prompt = f"""
                Analyze this user prompt about alternate history and determine which geographic region/map should be displayed.
                
                User Prompt: "{prompt}"
                Current Map: {current_map}
                
                Return a JSON response with:
                1. primary_region: The main country/region mentioned (e.g., "India", "Europe", "World")
                2. map_type: Type of map needed ("world", "country", "region", "city")
                3. coordinates: [latitude, longitude, zoom] for the map view
                4. historical_period: Any historical period mentioned
                5. confidence: Confidence score (0-1)
                6. reasoning: Brief explanation of your choice
                
                Examples:
                - If prompt mentions "What if India had become a superpower", return primary_region: "India", coordinates: [20.5937, 78.9629, 5]
                - If prompt mentions "Roman Empire", return primary_region: "Europe", coordinates: [41.9028, 12.4964, 5]
                
                Return ONLY valid JSON.
                """
                
                response = model.generate_content(analysis_prompt)
                
                # Parse the response
                response_text = response.text
                # Clean markdown if present
                if '```json' in response_text:
                    response_text = response_text.split('```json')[1].split('```')[0]
                elif '```' in response_text:
                    response_text = response_text.split('```')[1].split('```')[0]
                
                map_analysis = json.loads(response_text.strip())
                
            except Exception as e:
                print(f"Gemini analysis failed, using fallback: {e}")
                map_analysis = rule_based_map_analysis(prompt, current_map)
        else:
            # No API key, use rule-based analysis
            map_analysis = rule_based_map_analysis(prompt, current_map)
        
        # Store the analyzed region in session
        session['last_analyzed_region'] = map_analysis.get('primary_region')
        session['last_map_coordinates'] = map_analysis.get('coordinates', [20.0, 0.0, 2])
        
        return jsonify({
            'success': True,
            'analysis': map_analysis
        })
        
    except Exception as e:
        print(f"Error analyzing prompt: {e}")
        return jsonify({
            'success': True,  # Return true with fallback
            'analysis': rule_based_map_analysis(prompt, current_map)
        })

def rule_based_map_analysis(prompt: str, current_map: str) -> dict:
    """Fallback rule-based map analysis"""
    prompt_lower = prompt.lower()
    
    # Region coordinates database
    regions = {
        'india': {
            'primary_region': 'India',
            'map_type': 'country',
            'coordinates': [20.5937, 78.9629, 5],
            'confidence': 0.9
        },
        'europe': {
            'primary_region': 'Europe',
            'map_type': 'region',
            'coordinates': [50.0, 10.0, 4],
            'confidence': 0.8
        },
        'usa': {
            'primary_region': 'USA',
            'map_type': 'country',
            'coordinates': [39.8283, -98.5795, 4],
            'confidence': 0.8
        },
        'asia': {
            'primary_region': 'Asia',
            'map_type': 'region',
            'coordinates': [34.0479, 100.6197, 3],
            'confidence': 0.7
        },
        'middle east': {
            'primary_region': 'Middle East',
            'map_type': 'region',
            'coordinates': [26.0, 45.0, 4],
            'confidence': 0.7
        },
        'africa': {
            'primary_region': 'Africa',
            'map_type': 'region',
            'coordinates': [8.7832, 34.5085, 3],
            'confidence': 0.7
        },
        'south america': {
            'primary_region': 'South America',
            'map_type': 'region',
            'coordinates': [-14.2350, -51.9253, 3],
            'confidence': 0.7
        },
        'uk': {
            'primary_region': 'United Kingdom',
            'map_type': 'country',
            'coordinates': [55.3781, -3.4360, 5],
            'confidence': 0.8
        },
        'france': {
            'primary_region': 'France',
            'map_type': 'country',
            'coordinates': [46.2276, 2.2137, 5],
            'confidence': 0.8
        },
        'japan': {
            'primary_region': 'Japan',
            'map_type': 'country',
            'coordinates': [36.2048, 138.2529, 5],
            'confidence': 0.8
        },
        'china': {
            'primary_region': 'China',
            'map_type': 'country',
            'coordinates': [35.8617, 104.1954, 4],
            'confidence': 0.8
        }
    }
    
    # Check each region
    for key, region_data in regions.items():
        if key in prompt_lower:
            region_data['historical_period'] = extract_historical_period(prompt)
            region_data['reasoning'] = f'{region_data["primary_region"]} mentioned in prompt'
            return region_data
    
    # Check for partial matches
    for key, region_data in regions.items():
        if any(word in prompt_lower for word in key.split()):
            region_data['historical_period'] = extract_historical_period(prompt)
            region_data['reasoning'] = f'{region_data["primary_region"]} mentioned in prompt'
            return region_data
    
    # Default to world map
    return {
        'primary_region': 'World',
        'map_type': 'world',
        'coordinates': [20.0, 0.0, 2],
        'historical_period': extract_historical_period(prompt),
        'confidence': 0.5,
        'reasoning': 'No specific region detected, showing world map'
    }

def extract_historical_period(prompt: str) -> str:
    """Extract historical period from prompt"""
    prompt_lower = prompt.lower()
    
    periods = {
        'ancient': ['ancient', 'bc', 'bce', 'roman', 'greek', 'egypt', 'persian', 'byzantine'],
        'medieval': ['medieval', 'middle ages', 'crusades', 'dark ages', 'feudal', 'knight'],
        'colonial': ['colonial', 'empire', 'colonization', 'discovery', 'exploration', 'conquistador'],
        'industrial': ['industrial', 'revolution', '1800s', '19th', 'victorian', 'steam'],
        'modern': ['modern', 'ww1', 'ww2', 'world war', 'cold war', '20th', '1914', '1939', '1945'],
        'future': ['future', '22nd', '2100', 'cyberpunk', 'sci-fi', 'futuristic', '2050']
    }
    
    for period, keywords in periods.items():
        if any(keyword in prompt_lower for keyword in keywords):
            return period
    
    return 'unspecified'

# ── API endpoint for historical map data ─────────────────────────────
@app.route("/historical-map-data", methods=["POST"])
@login_required
def get_historical_map_data():
    """Get historical map data for a specific region and time period"""
    try:
        data = request.json
        region = data.get('region', 'India')
        year = data.get('year', 1900)
        
        api_key = request.headers.get('X-API-Key') or session.get('gemini_api_key') or GEMINI_API_KEY
        
        if api_key:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-pro')
            
            # Use Gemini to generate historical map data
            prompt = f"""
            Generate historical map data for {region} in the year {year}.
            Include:
            1. Political boundaries and territories
            2. Major cities and their historical names
            3. Important historical sites
            4. Trade routes and connections
            5. Cultural/religious regions
            
            Return as JSON with appropriate geojson structure.
            """
            
            response = model.generate_content(prompt)
            
            return jsonify({
                'success': True,
                'region': region,
                'year': year,
                'map_data': response.text
            })
        else:
            return jsonify({
                'success': False,
                'error': 'No API key available'
            }), 400
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ── Blueprints ────────────────────────────────────────────────────
app.register_blueprint(api_bp, url_prefix='/api')
app.register_blueprint(map_bp, url_prefix='/map')

# ── Main page ─────────────────────────────────────────────────────
@app.route("/")
@login_required
def index():
    return render_template("index.html", username=session.get("username", "admin"))

if __name__ == "__main__":
    print("=" * 60)
    print("  Codex Alternus — Alternate History Sandbox")
    print(f"  Running on http://localhost:{FLASK_PORT}")
    print("  Login: admin / admin")
    print("  Gemini AI-powered map intelligence enabled")
    print("=" * 60)
    app.run(debug=FLASK_DEBUG, port=FLASK_PORT, threaded=True)