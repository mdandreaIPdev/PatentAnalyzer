# HVAC Patent Explorer Setup

## 1. Set up OpenAI API Key

Create a `.env` file in the project root with:

```
OPENAI_API_KEY=your_openai_api_key_here
```

Or set the environment variable directly:
```bash
export OPENAI_API_KEY=your_openai_api_key_here
```

## 2. Install Dependencies

```bash
pip install -r requirements.txt
```

## 3. Usage

Check system status:
```bash
python -m hvac_patents status
```

Process the patent data:
```bash
python -m hvac_patents load
```

Browse results:
```bash
python -m hvac_patents list-keys
python -m hvac_patents walk --key "Thermal Management"
```

Launch dashboard:
```bash
python -m hvac_patents dashboard
``` 