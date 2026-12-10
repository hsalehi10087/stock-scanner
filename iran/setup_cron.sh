#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════
#  Iran Bottom-10 — راه‌اندازی cron job روی سرور ایرانی
#  اجرا: bash setup_cron.sh
# ═══════════════════════════════════════════════════════════════════════════

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="$HOME/iran_bottom10"
SCRIPT_NAME="iran_bottom10.py"
ENV_FILE="$INSTALL_DIR/.env"
LOG_FILE="$INSTALL_DIR/agent.log"
CRON_SCRIPT="$INSTALL_DIR/run_agent.sh"

echo "═══════════════════════════════════════════════════"
echo "  Iran Bottom-10 YTD Agent — راه‌اندازی"
echo "═══════════════════════════════════════════════════"

# ── 1. ساخت پوشه ───────────────────────────────────────────────────────────
mkdir -p "$INSTALL_DIR"
cp "$SCRIPT_DIR/$SCRIPT_NAME" "$INSTALL_DIR/"
echo "✅ اسکریپت کپی شد به: $INSTALL_DIR"

# ── 2. نصب پیش‌نیازها ──────────────────────────────────────────────────────
echo ""
echo "نصب پیش‌نیازهای Python..."
pip3 install --quiet requests pytz 2>/dev/null || pip install --quiet requests pytz
echo "✅ پیش‌نیازها نصب شدند"

# ── 3. فایل .env با اطلاعات تلگرام ────────────────────────────────────────
echo ""
if [ -f "$ENV_FILE" ]; then
    echo "فایل .env از قبل موجود است:"
    cat "$ENV_FILE"
    echo ""
    read -p "آیا می‌خواهید دوباره وارد کنید؟ [y/N] " redo
    if [[ "$redo" =~ ^[Yy]$ ]]; then
        rm "$ENV_FILE"
    fi
fi

if [ ! -f "$ENV_FILE" ]; then
    echo "لطفاً اطلاعات تلگرام را وارد کنید:"
    echo ""
    read -p "TELEGRAM_BOT_TOKEN: " BOT_TOKEN
    read -p "TELEGRAM_CHAT_ID: "   CHAT_ID

    cat > "$ENV_FILE" <<EOF
TELEGRAM_BOT_TOKEN=$BOT_TOKEN
TELEGRAM_CHAT_ID=$CHAT_ID
EOF
    chmod 600 "$ENV_FILE"
    echo "✅ فایل .env ساخته شد"
fi

# ── 4. اسکریپت اجرا (wrapper) ─────────────────────────────────────────────
cat > "$CRON_SCRIPT" <<'WRAPPER'
#!/bin/bash
# Wrapper برای اجرای ایجنت با متغیرهای محیطی
INSTALL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# بارگذاری .env
export $(grep -v '^#' "$INSTALL_DIR/.env" | xargs)

# اجرای اسکریپت
PYTHON=$(which python3 || which python)
echo "──────────────────────────────────────"
echo "$(date '+%Y-%m-%d %H:%M:%S') — شروع اجرا"
"$PYTHON" "$INSTALL_DIR/iran_bottom10.py"
EXIT_CODE=$?
echo "$(date '+%Y-%m-%d %H:%M:%S') — پایان (exit: $EXIT_CODE)"
WRAPPER

chmod +x "$CRON_SCRIPT"
echo "✅ اسکریپت اجرا ساخته شد"

# ── 5. تست اولیه ───────────────────────────────────────────────────────────
echo ""
echo "در حال تست اتصال به tsetmc.com..."
source "$ENV_FILE"
PYTHON=$(which python3 || which python)
TEST_RESULT=$("$PYTHON" -c "
import requests
try:
    r = requests.get('http://service.tsetmc.com/tsev2/data/TseClient2.aspx?t=Instrument',
                     timeout=10, headers={'User-Agent': 'Mozilla/4.0'})
    print('OK' if r.status_code == 200 else f'HTTP {r.status_code}')
except Exception as e:
    print(f'FAIL: {e}')
" 2>&1)

if [[ "$TEST_RESULT" == "OK" ]]; then
    echo "✅ اتصال به tsetmc.com برقرار است"
else
    echo "⚠️  خطا در اتصال: $TEST_RESULT"
    echo "   مطمئن شوید این سرور در ایران است و به اینترنت دسترسی دارد"
fi

# ── 6. اضافه کردن cron job ────────────────────────────────────────────────
echo ""
echo "زمان اجرا: هر روز ساعت ۲۰:۰۰ تهران (۱۶:۳۰ UTC)"
echo ""

# ساعت ۲۰:۰۰ تهران = UTC+3:30 = ۱۶:۳۰ UTC
CRON_ENTRY="30 16 * * * $CRON_SCRIPT >> $LOG_FILE 2>&1"

# بررسی اینکه cron از قبل اضافه نشده باشد
if crontab -l 2>/dev/null | grep -q "iran_bottom10"; then
    echo "⚠️  Cron job از قبل موجود است:"
    crontab -l | grep "iran_bottom10"
    echo ""
    read -p "آیا می‌خواهید جایگزین شود؟ [y/N] " replace
    if [[ "$replace" =~ ^[Yy]$ ]]; then
        (crontab -l 2>/dev/null | grep -v "iran_bottom10"; echo "$CRON_ENTRY") | crontab -
        echo "✅ Cron job به‌روزرسانی شد"
    fi
else
    (crontab -l 2>/dev/null; echo "$CRON_ENTRY") | crontab -
    echo "✅ Cron job اضافه شد"
fi

echo ""
echo "Cron job فعلی:"
crontab -l | grep -v "^#" | grep -v "^$" || echo "(خالی)"

# ── 7. اجرای یک‌بار فوری (اختیاری) ──────────────────────────────────────
echo ""
read -p "آیا می‌خواهید همین الان ایجنت را یک‌بار اجرا کنید؟ [y/N] " run_now
if [[ "$run_now" =~ ^[Yy]$ ]]; then
    echo "در حال اجرا..."
    echo "" >> "$LOG_FILE"
    bash "$CRON_SCRIPT" 2>&1 | tee -a "$LOG_FILE"
fi

# ── 8. خلاصه ──────────────────────────────────────────────────────────────
echo ""
echo "═══════════════════════════════════════════════════"
echo "  ✅ راه‌اندازی کامل شد"
echo "═══════════════════════════════════════════════════"
echo ""
echo "📁 مسیر نصب:  $INSTALL_DIR"
echo "📄 اسکریپت:   $INSTALL_DIR/$SCRIPT_NAME"
echo "🔑 تنظیمات:   $ENV_FILE"
echo "📋 لاگ:       $LOG_FILE"
echo "⏰ زمان اجرا: هر روز ساعت ۲۰:۰۰ تهران"
echo ""
echo "دستورات مفید:"
echo "  مشاهده لاگ:    tail -f $LOG_FILE"
echo "  اجرای دستی:    bash $CRON_SCRIPT"
echo "  حذف cron job:  crontab -e  (سپس خط iran_bottom10 را پاک کنید)"
echo ""
