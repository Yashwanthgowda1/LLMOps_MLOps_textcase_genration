# LLMOps_MLOps_textcase_genration
This is the simple ai model application integrations


# Create virtual environment
python3 -m venv .venv

# Activate and install dependencies
source /workspaces/LLMOps_MLOps_textcase_genration/.venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt




# Run from the repository root
uvicorn Mock_api_insurance.Api_mock.Mock_api:app --reload --port 8000

# activate env
.\.venv\Scripts\Activate.ps1


## pytets cmd 
python -m pytest -v tests\test_token_metadata.py

python -m pytest tests/test_token_metadata.py -v --html=reports/token_report.html --self-contained-html