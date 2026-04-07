from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import os
import shutil
import tempfile
from pathlib import Path
from language_detection_agent import LanguageDetectionAgent

app = FastAPI(title="Language Detection API")

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create static directory if it doesn't exist
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)

@app.post("/analyze")
async def analyze_files(files: list[UploadFile] = File(...)):
    # Create a temporary directory to store the uploaded files
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        
        for file in files:
            # Handle both single files and potentially nested files if folder upload is used
            # Some browsers might send paths in the filename (not standard but possible with webkitdirectory)
            file_path = tmp_path / file.filename
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            with file_path.open("wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        
        # Initialize the agent
        agent = LanguageDetectionAgent()
        
        try:
            # Call agent with the temporary directory path
            # If only one file was uploaded and it was a ZIP, load_path handles it.
            # Otherwise, it loads the directory.
            if len(files) == 1 and files[0].filename.endswith(".zip"):
                agent.load_path(str(tmp_path / files[0].filename))
            else:
                agent.load_path(tmp_dir)
            
            # Run analysis
            result = agent.analyze()
            
            if "error" in result:
                raise HTTPException(status_code=400, detail=result["error"])
            
            return result
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

# Mount static files (HTML, CSS, JS)
app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
