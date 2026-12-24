#!/bin/bash
# Cai lenh twofold cho tai khoan dang dung. Khong can quyen admin.
set -e
NGUON="$(cd "$(dirname "$0")" && pwd)"
NHA="$HOME/.twofold"

if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
  echo "Can Python 3.9 tro len. Neu may hien bang cai Command Line Tools thi bam Install, doi xong roi chay lai lenh nay."
  exit 1
fi

echo "1/3 Tao moi truong rieng trong $NHA"
mkdir -p "$NHA/app" "$HOME/.local/bin"
cp -R "$NGUON/app/." "$NHA/app/"
cp "$NGUON/khoi_dong.py" "$NHA/"
[ -x "$NHA/venv/bin/python" ] || python3 -m venv "$NHA/venv"

echo "2/3 Tai thu vien (can mang, chi lan dau)"
"$NHA/venv/bin/python" -m pip install --quiet --upgrade pip
"$NHA/venv/bin/python" -m pip install --quiet -r "$NHA/app/requirements.txt"

echo "3/3 Tao lenh twofold"
cat > "$HOME/.local/bin/twofold" <<EOF
#!/bin/bash
exec "$NHA/venv/bin/python" "$NHA/khoi_dong.py" "\$@"
EOF
chmod +x "$HOME/.local/bin/twofold"
if ! grep -qs 'HOME/.local/bin' "$HOME/.zshrc"; then
  printf '\n# them boi twofold\nexport PATH="$HOME/.local/bin:$PATH"\n' >> "$HOME/.zshrc"
fi

echo
echo "Xong. Mo cua so Terminal moi roi go: twofold"
