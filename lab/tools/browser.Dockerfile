FROM mcr.microsoft.com/playwright/python:v1.51.0-noble
RUN pip install --no-cache-dir playwright==1.51.0
CMD ["python","/lab/browser.py"]
