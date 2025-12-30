# Railway Deployment Guide

## ⚠️ Important Considerations

This app was designed as a **desktop application** with local file uploads. Deploying to Railway has some limitations:

### Limitations on Railway
1. **No Persistent Storage (by default)**: Uploaded .db files and saved projects won't persist between deployments or restarts
2. **Shared Sessions**: Multiple users would share the same session state (not ideal)
3. **File Size Limits**: Large Themis databases may hit upload limits
4. **Memory Constraints**: Railway free tier has limited RAM

### When Railway Makes Sense
- ✅ Demo/testing purposes
- ✅ Personal use with Railway's persistent volumes
- ✅ Single-user deployments
- ❌ Multi-user production app (needs architecture changes)

---

## Railway Deployment Steps

### 1. Prerequisites
- Railway account (https://railway.app)
- GitHub repository with this code
- OpenAI API key

### 2. Push to GitHub

```bash
cd "C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions"

# Initialize git if not already done
git init
git add .
git commit -m "Prepare for Railway deployment"

# Create GitHub repo and push
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

### 3. Deploy on Railway

#### Option A: Railway Web Dashboard
1. Go to https://railway.app/new
2. Click "Deploy from GitHub repo"
3. Select your repository
4. Railway will auto-detect the configuration

#### Option B: Railway CLI
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Initialize project
railway init

# Add environment variable
railway variables set OPENAI_API_KEY=sk-your-key-here

# Deploy
railway up
```

### 4. Configure Environment Variables

In Railway Dashboard → Variables, add:
```
OPENAI_API_KEY=sk-your-openai-key-here
```

### 5. Optional: Add Persistent Storage

For uploaded databases to persist:

1. In Railway Dashboard → Your Project
2. Click "Add Volume"
3. Mount path: `/app/uploads`
4. Update code to save uploads to `/app/uploads`

---

## Files Included for Railway

✅ **Procfile** - Tells Railway how to start the app
✅ **railway.toml** - Railway configuration
✅ **requirements.txt** - Python dependencies
✅ **.streamlit/config.toml** - Streamlit server config

---

## Configuration Details

### Procfile
```
web: streamlit run app/main.py --server.port=$PORT --server.address=0.0.0.0 --server.headless=true
```

### Port Binding
Railway provides a `$PORT` environment variable. Streamlit automatically binds to this.

### Health Checks
Railway will check the root path `/` to ensure the app is running.

---

## Post-Deployment

### Access Your App
```
https://your-app-name.up.railway.app
```

### Monitor Logs
```bash
railway logs
```

### Update Deployment
```bash
git add .
git commit -m "Update"
git push
# Railway auto-deploys on push
```

---

## Troubleshooting

### App Won't Start
- Check logs: `railway logs`
- Verify OPENAI_API_KEY is set
- Check memory usage (may need to upgrade plan)

### Uploads Don't Persist
- Add Railway volume (see step 5 above)
- OR accept that uploads are temporary

### Port Binding Errors
- Ensure Streamlit uses `$PORT` variable (already configured)

### Out of Memory
- Upgrade Railway plan
- OR reduce batch size in Configure settings
- OR use smaller databases

---

## Cost Estimates

### Railway Pricing (as of 2024)
- **Free Tier**: $5 credit/month, 512MB RAM, 1GB disk
- **Hobby Plan**: $5/month for 8GB RAM, 100GB disk
- **Pro Plan**: $20/month for more resources

### OpenAI API Costs
- Embeddings: ~$0.13 per 1M tokens
- Chat: ~$0.15-$60 per 1M tokens (depending on model)
- For 1000 patents: ~$2-5 in embedding costs

---

## Alternative: Docker Deployment

If you want more control, you can deploy using Docker:

```dockerfile
# Dockerfile (create this)
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD streamlit run app/main.py --server.port=$PORT --server.address=0.0.0.0 --server.headless=true
```

Then deploy the Docker image to Railway.

---

## Recommended: Keep as Desktop App

**For most use cases, this app works best as a desktop .exe** because:
- No cloud hosting costs
- Full file system access
- Better performance
- No upload size limits
- Complete privacy (no data leaves your machine)

Deploy to Railway only if you need:
- Remote access from any device
- Sharing with specific users
- Demo/testing environment

---

## Need Help?

- Railway Docs: https://docs.railway.app
- Railway Discord: https://discord.gg/railway
- Streamlit Deployment: https://docs.streamlit.io/streamlit-community-cloud/deploy-your-app
