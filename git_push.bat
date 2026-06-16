# Keep the sessions_db directory
touch sessions_db/.gitkeep
git add .gitignore sessions_db/.gitkeep
git rm --cached sessions_db/tutor.db 2>/dev/null
git commit -m "chore: 清理垃圾文件，完善 .gitignore"
git push origin main