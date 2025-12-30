# Railway Deployment - Quick Start

## ⚡ 5-Minute Deploy

### Step 1: Push to GitHub
```bash
cd "C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions"

# Add .gitignore entries (already done)
git add .
git commit -m "Ready for Railway deployment"
git push
```

### Step 2: Deploy on Railway

1. Go to **https://railway.app/new**
2. Click **"Deploy from GitHub repo"**
3. Select your repository
4. Railway auto-detects and deploys ✓

### Step 3: Add API Key

In Railway Dashboard:
1. Click your project → **Variables**
2. Add: `OPENAI_API_KEY` = `sk-your-key-here`
3. Click **Redeploy**

### Done! 🎉

Your app will be at: `https://your-app.up.railway.app`

---

## ⚠️ Important Notes

### This App Was Built for Desktop
- **Uploaded files won't persist** between restarts (Railway is stateless)
- **Best for**: Personal use, demos, testing
- **Not ideal for**: Multi-user production

### File Persistence (Optional)

To keep uploaded .db files:
1. Railway Dashboard → **Add Volume**
2. Mount path: `/app/uploads`

---

## Files Already Configured ✓

- ✅ `Procfile` - Startup command
- ✅ `railway.toml` - Railway config
- ✅ `requirements.txt` - Dependencies
- ✅ `.streamlit/config.toml` - Streamlit server settings
- ✅ `.gitignore` - Ignore secrets and build files

---

## Costs

### Railway
- **Free**: $5 credit/month (enough for light testing)
- **Hobby**: $5/month (personal projects)

### OpenAI API
- **Embeddings**: ~$2-5 per 1000 patents
- **Chat**: Pay as you go

---

## Recommendation

**Keep using the .exe for daily work** and only deploy to Railway if you need:
- Remote access from multiple devices
- Sharing with specific people
- Demo environment

The desktop app is faster, cheaper, and more private!

---

See `RAILWAY_DEPLOYMENT.md` for full documentation.
