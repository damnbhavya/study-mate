# StudyMate

A multi-agent learning assistant that helps you study any topic through AI-powered content generation.

## Features

- **Topic Analysis**: Break down complex subjects into manageable subtopics
- **Quiz Generation**: Create personalized multiple-choice questions
- **Study Planning**: Get structured learning schedules with activities
- **Session Memory**: Track your learning progress across topics
- **Interactive Mode**: Ask questions and get immediate study plans

## Installation

### Step 1: Prerequisites
Ensure you have the following installed on your system:
- **Python 3.10 or higher** (check with `python --version`)
- **Git** (for cloning the repository)
- **Text editor** (VS Code, Notepad++, etc.)

### Step 2: Clone the Repository
```bash
# Clone the repository
git clone https://github.com/your-username/studymate.git

# Navigate to project directory
cd studymate
```

### Step 3: Set Up Python Environment (Recommended)
```bash
# Create virtual environment
python -m venv studymate-env

# Activate virtual environment
# On Windows:
studymate-env\Scripts\activate
# On macOS/Linux:
source studymate-env/bin/activate
```

### Step 4: Install Dependencies
```bash
# Install required packages
pip install -r requirements.txt
```

### Step 5: Get Google Gemini API Key
1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the generated API key

### Step 6: Configure Environment
```bash
# Copy example environment file
cp .env.example .env

# Edit .env file and add your API key
# Open .env in your text editor and replace:
# GEMINI_API_KEY=your_api_key_here
# With your actual API key (keep it private!)
```

## How to Run

### Method 1: Command Line
```bash
# Make sure you're in the project directory
cd studymate

# Activate virtual environment (if created)
studymate-env\Scripts\activate  # Windows
# source studymate-env/bin/activate  # macOS/Linux

# Run the application
python main.py
```

### Method 2: Direct Python
```bash
# If Python is in your PATH
python main.py

# Or use specific Python version
python3 main.py
```

### Expected Output
When you run the application, you should see:
```
starting studymate...
StudyMate Learning Assistant
Built with Gemini AI
========================================
StudyMate initialized
Multi-agent learning system ready
- topic analysis
- quiz generation
- study planning

STUDYMATE MENU
==============================
1. Interactive Mode - Ask your own questions
2. Quick Test - Single topic test
==============================
Choose an option (1-2) or 'q' to quit:
```

### Using the Application

**Option 1 - Interactive Mode:**
1. Type `1` and press Enter
2. Enter any topic you want to study when prompted
3. Wait for AI to generate content (may take 10-30 seconds)
4. Review the topic breakdown, quiz questions, and study plan

**Option 2 - Quick Test:**
1. Type `2` and press Enter
2. Enter a specific topic
3. Enter your name (or press Enter for default)
4. Get focused study content for that topic

**To Exit:**
- Type `q` or `quit` at any prompt
- Or press `Ctrl+C` to force quit

Example topics you can study:
- Programming concepts (python functions, data structures)
- Science subjects (chemistry, physics, biology)
- History topics (world war 2, ancient civilizations)
- Math concepts (calculus, algebra, statistics)
- Any educational subject

## How It Works

StudyMate uses three specialized agents:

1. **Topic Breakdown Agent**: Analyzes your topic and creates structured subtopics with explanations
2. **Quiz Generator Agent**: Creates relevant multiple-choice questions based on the topic
3. **Study Plan Agent**: Builds a personalized learning schedule with time estimates

All content is generated using Google's Gemini AI, so you can study virtually any subject.

## Requirements

- Python 3.10+
- Google Gemini API key (get one at https://makersuite.google.com)
- Internet connection for AI content generation

## Project Structure

```
studymate/
├── main.py              # main application
├── agents/              # ai agents
│   ├── topic_breakdown_agent.py
│   ├── quiz_generator_agent.py
│   └── study_plan_agent.py
├── services/            # core services
│   ├── gemini_service.py
│   ├── session_manager.py
│   └── memory_manager.py
├── tools/               # learning utilities
│   └── study_tools.py
└── utils/               # helper functions
    └── simple_logger.py
```

## Configuration

Edit `.env` file:
```
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-flash
DEBUG=false
LOG_LEVEL=info
```

## Examples

**Interactive session:**
```
What would you like to study? machine learning algorithms

# StudyMate will provide:
# - Topic breakdown with 4-5 subtopics
# - 5 multiple choice questions
# - Structured study plan with time estimates
```

**Quick test:**
```
Enter a topic to study: javascript promises
Your name: alex

# Get focused content for single topic
```

## Troubleshooting

### Common Issues and Solutions

**1. Python not found error:**
```bash
# Error: 'python' is not recognized
# Solution: Install Python from python.org or use:
python3 main.py
# Or add Python to your system PATH
```

**2. Module import errors:**
```bash
# Error: ModuleNotFoundError: No module named 'google'
# Solution: Install dependencies
pip install -r requirements.txt

# If still fails, try:
pip install google-generativeai python-dotenv
```

**3. API key errors:**
```bash
# Error: GEMINI_API_KEY not found in environment variables
# Solution: Check your .env file contains:
GEMINI_API_KEY=your_actual_api_key_here

# Make sure there are no spaces around the = sign
# Make sure the file is named .env (not .env.txt)
# NEVER share your API key publicly!
```

**4. Permission errors:**
```bash
# Error: Permission denied
# Solution on Windows: Run command prompt as administrator
# Solution on macOS/Linux: Use sudo if needed
sudo python main.py
```

**5. Network/API errors:**
- Check your internet connection
- Verify your API key is valid at [Google AI Studio](https://makersuite.google.com)
- The app includes fallback content if API calls fail

### Verification Steps

**Test your setup:**
```bash
# Test Python installation
python --version
# Should show Python 3.10 or higher

# Test package installation
python -c "import google.generativeai; print('Success')"
# Should print 'Success'

# Test environment file
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('API key found' if os.getenv('GEMINI_API_KEY') else 'API key missing')"
# Should print 'API key found'
```

**If all tests pass but app still fails:**
1. Check the logs folder for error details
2. Try running with Python directly: `python -c "import main"`
3. Contact support with the error message