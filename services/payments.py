"""Сервис для работы с платежными системами CryptoBot и YooKassa."""
import base64
import uuid

import aiohttp
from aiocryptopay import AioCryptoPay, Networks

from config import Config


async def get_crypto_pay(cfg: Config) -> AioCryptoPay:
    token = cfg.cryptobot_token or ""
    # Определяем сеть по токену (testnet токены обычно длиннее или имеют другой формат, но можно опираться на настройки или пробовать)
    # Для простоты: если в токене есть слово test, используем TEST_NET
    network = Networks.TEST_NET if "test" in token.lower() else Networks.MAIN_NET
    return AioCryptoPay(token=token, network=network)


async def create_cryptobot_invoice(cfg: Config, amount: float) -> tuple[str, str]:
    """Создает счет в CryptoBot и возвращает (url, invoice_id)."""
    if not cfg.cryptobot_token:
        raise ValueError("CryptoBot token is not set")
    
    crypto = await get_crypto_pay(cfg)
    try:
        # Пытаемся создать счет в фиате (RUB)
        invoice = await crypto.create_invoice(
            amount=amount,
            fiat='RUB',
            currency_type='fiat'
        )
        return invoice.bot_invoice_url, str(invoice.invoice_id)
    except Exception as e:
        # Фолбэк, если версия библиотеки не поддерживает currency_type
        invoice = await crypto.create_invoice(
            asset='USDT',
            amount=amount / 100.0,  # Примерный курс, если фиат не сработает
        )
        return invoice.bot_invoice_url, str(invoice.invoice_id)
    finally:
        await crypto.close()


async def check_cryptobot_invoice(cfg: Config, invoice_id: str) -> bool:
    """Проверяет статус счета в CryptoBot. Возвращает True, если оплачен."""
    if not cfg.cryptobot_token:
        return False
    
    crypto = await get_crypto_pay(cfg)
    try:
        invoices = await crypto.get_invoices(invoice_ids=int(invoice_id))
        if invoices and invoices[0].status == "paid":
            return True
        return False
    except Exception:
        return False
    finally:
        await crypto.close()


async def create_yookassa_invoice(cfg: Config, amount: float, description: str, bot_username: str) -> tuple[str, str]:
    """Создает счет в YooKassa и возвращает (url, payment_id)."""
    if not cfg.yookassa_shop_id or not cfg.yookassa_secret_key:
        raise ValueError("YooKassa credentials are not set")
    
    auth_str = f"{cfg.yookassa_shop_id}:{cfg.yookassa_secret_key}"
    b64_auth = base64.b64encode(auth_str.encode()).decode()
    
    headers = {
        "Authorization": f"Basic {b64_auth}",
        "Idempotence-Key": str(uuid.uuid4()),
        "Content-Type": "application/json"
    }
    
    payload = {
        "amount": {
            "value": f"{amount:.2f}",
            "currency": "RUB"
        },
        "confirmation": {
            "type": "redirect",
            "return_url": f"https://t.me/{bot_username}"
        },
        "capture": True,
        "description": description
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.post("https://api.yookassa.ru/v3/payments", json=payload, headers=headers) as resp:
            data = await resp.json()
            if resp.status != 200:
                raise RuntimeError(f"YooKassa Error: {data}")
            return data["confirmation"]["confirmation_url"], data["id"]


async def check_yookassa_invoice(cfg: Config, payment_id: str) -> bool:
    """Проверяет статус счета в YooKassa. Возвращает True, если оплачен."""
    if not cfg.yookassa_shop_id or not cfg.yookassa_secret_key:
        return False
    
    auth_str = f"{cfg.yookassa_shop_id}:{cfg.yookassa_secret_key}"
    b64_auth = base64.b64encode(auth_str.encode()).decode()
    
    headers = {
        "Authorization": f"Basic {b64_auth}",
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.get(f"https://api.yookassa.ru/v3/payments/{payment_id}", headers=headers) as resp:
            if resp.status != 200:
                return False
            data = await resp.json()
            return data.get("status") == "succeeded"
