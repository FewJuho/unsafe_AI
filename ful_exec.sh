for f in lab/cases/[0-9]*.json; do
  echo "===== $f ====="
  python3 -m graphguard "$f"
done