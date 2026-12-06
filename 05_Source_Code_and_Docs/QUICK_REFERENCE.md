# ⚡ Quick Reference Card

## 🚀 Deploy Commands

```powershell
# Automated deployment (easiest)
.\deploy.ps1

# Manual deployment
railway login
railway init
railway variables set GROQ_API_KEY="your_key"
railway variables set GEMINI_API_KEY="your_key"
railway up

# Verify before deploying
python verify_deployment.py
```

## 📊 Monitor & Manage

```powershell
railway logs              # View execution logs
railway logs --build      # View build logs
railway status            # Check deployment status
railway open              # Open Railway dashboard
railway variables         # List environment variables
railway down              # Stop service
```

## 🔑 Required Environment Variables

```bash
GROQ_API_KEY=your_groq_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
RAILSWITCH_MODELS=qwen/qwen3.8-27b,gemini-3.5-flash-lite
PYTHONPATH=.
```

## 📚 Documentation Index

| File | Purpose | Read Time |
|------|---------|-----------|
| **START_HERE.md** ⭐ | Navigation hub | 3 min |
| **RAILWAY_QUICKSTART.md** | Quick deploy | 2 min |
| **DEPLOYMENT.md** | Complete guide | 10 min |
| **ARCHITECTURE.md** | System design | 15 min |
| **DEPLOYMENT_OPTIONS.md** | Platform comparison | 8 min |
| **DEPLOYMENT_SUMMARY.md** | Checklist | 5 min |
| **DEPLOYMENT_FILES.md** | File details | 10 min |

## 🔧 Configuration Files

| File | Purpose |
|------|---------|
| `requirements.txt` | Python dependencies |
| `runtime.txt` | Python version |
| `Procfile` | Start command |
| `nixpacks.toml` | Build config |
| `railway.toml` | Railway settings |
| `.env.example` | Env vars template |

## 🛠️ Troubleshooting

### "Railway CLI not found"
```powershell
npm install -g @railway/cli
```

### "Build failed"
```powershell
railway logs --build
```

### "API errors"
```powershell
railway variables  # Check if keys are set
```

### "No topology files"
```powershell
ls data/topologies/*.json  # Should show 57 files
```

## 💰 Cost Breakdown

| Tier | Cost | Included |
|------|------|----------|
| **Free** | $5 credit/month | Testing & development |
| **Hobby** | $5/month + usage | Production use |
| **Your app** | ~$1-3/month | Occasional runs |

## 🎯 Deployment Flow

```
1. Install Railway CLI
2. Get API keys (GROQ + Gemini)
3. Run: .\deploy.ps1
4. Monitor: railway logs
5. Done! ✅
```

## 🔗 Useful Links

- **Railway**: https://railway.app
- **GROQ API**: https://console.groq.com
- **Gemini API**: https://makersuite.google.com/app/apikey
- **Railway Docs**: https://docs.railway.app
- **Railway Discord**: https://discord.gg/railway

## ⌨️ Keyboard Shortcuts (Railway Dashboard)

| Key | Action |
|-----|--------|
| `Ctrl + K` | Command palette |
| `L` | View logs |
| `D` | View deployments |
| `S` | View settings |
| `V` | View variables |

## 📋 Pre-Deployment Checklist

- [ ] Railway account created
- [ ] GROQ API key obtained
- [ ] Gemini API key obtained
- [ ] Railway CLI installed
- [ ] Project verified (`python verify_deployment.py`)
- [ ] Ready to deploy!

## 🎓 Learning Path

### Beginner
1. Read **START_HERE.md** (3 min)
2. Run `.\deploy.ps1`
3. Monitor with `railway logs`

### Intermediate
1. Read **RAILWAY_QUICKSTART.md** (2 min)
2. Deploy manually with Railway CLI
3. Set up scheduled runs

### Advanced
1. Read **ARCHITECTURE.md** (15 min)
2. Customize configuration files
3. Build dashboard on Vercel
4. Set up monitoring & alerts

## 🚨 Common Errors

| Error | Solution |
|-------|----------|
| `ModuleNotFoundError` | Add package to `requirements.txt` |
| `API key invalid` | Check `railway variables` |
| `Build timeout` | Increase in `railway.toml` |
| `Out of memory` | Upgrade Railway plan |
| `Permission denied` | Check Railway IAM settings |

## 🔄 Update Deployment

```powershell
# After making changes
git add .
git commit -m "Update"
git push

# Or redeploy directly
railway up
```

## 📞 Get Help

| Issue | Contact |
|-------|---------|
| Railway platform | [discord.gg/railway](https://discord.gg/railway) |
| Deployment setup | See DEPLOYMENT.md |
| Project code | Check README.md |
| Architecture | See ARCHITECTURE.md |

## ⚡ One-Liner Deploy

```powershell
railway login; railway init; railway variables set GROQ_API_KEY="YOUR_KEY"; railway variables set GEMINI_API_KEY="YOUR_KEY"; railway up
```

---

**🎯 Quick Start**: Open **START_HERE.md** and follow the guide!
