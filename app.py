"""
Entry point for Streamlit Community Cloud and local execution.
"""
import os
import runpy

if __name__ == "__main__":
    dashboard_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "secondDASHBOARD.py")
    runpy.run_path(dashboard_script, run_name="__main__")
