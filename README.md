# LLMOps_MLOps_textcase_genration
This is the simple ai model application integrations


# Create virtual environment
python3 -m venv .venv

# Activate and install dependencies
source /workspaces/LLMOps_MLOps_textcase_genration/.venv/bin/activate
pip install --upgrade pip
pip install -r requirments.txt

python -m uvicorn Mock_api_insurance.Api_mock.Mock_api:app --reload --port 8001

source .venv/bin/activate


python3 -m graphify extract .