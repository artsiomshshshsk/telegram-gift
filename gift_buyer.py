#!/usr/bin/env python3
"""
Telegram Gift Buyer Script
Automatically polls for gifts and buys the most expensive affordable limited gift in stock.
"""

import asyncio
import time
import argparse
from telethon import functions, types
from telethon.errors import FloodWaitError, RPCError
from telethon.sync import TelegramClient

# Configuration
SESSION = "gifts"

# Polling settings
BASE_POLL_INTERVAL = 0.25
MAX_POLL_INTERVAL = 3.0

class GiftBuyer:
    def __init__(self, balance: int):
        self.balance = balance
        self.current_hash = 0
        self.next_interval = BASE_POLL_INTERVAL
        self.gifts_cache = {}
        self.autobuy_enabled = False
        self.autobuy_task = None
        
    def describe_gift(self, g: types.StarGift) -> str:
        """Create a human-readable description of a gift"""
        parts = [
            f"ID={getattr(g, 'id', None)}",
            f"price={getattr(g, 'stars', None)}⭐",
        ]
        
        # Stock information
        if getattr(g, "availability_total", None) is not None:
            parts.append(
                f"stock={getattr(g, 'availability_remains', None)}/{getattr(g, 'availability_total', None)}"
            )
        
        # Upgrade information
        if getattr(g, "upgrade_stars", None) is not None:
            parts.append(f"upgrade={g.upgrade_stars}⭐")
        
        # Status flags
        if getattr(g, "sold_out", None):
            parts.append("SOLD OUT")
        if getattr(g, "limited", None):
            parts.append("limited")
        if getattr(g, "birthday", None):
            parts.append("birthday")
            
        return " | ".join(parts)
    
    def is_gift_affordable(self, gift: types.StarGift) -> bool:
        """Check if gift is affordable with current balance"""
        price = getattr(gift, 'stars', 0) or 0
        return price <= self.balance
    
    def is_gift_buyable(self, gift: types.StarGift, require_limited: bool = True, require_stock: bool = True) -> bool:
        """Check if gift can be bought (optionally in stock, not sold out, optionally limited)"""
        if getattr(gift, 'sold_out', False):
            return False
        
        if require_limited and not getattr(gift, 'limited', False):
            return False
            
        if require_stock:
            remains = getattr(gift, 'availability_remains', 0) or 0
            return remains > 0
        else:
            return True
    
    def find_best_gift(self, gifts: list) -> types.StarGift:
        """Find the most expensive affordable limited gift in stock"""
        buyable_gifts = [
            g for g in gifts 
            if self.is_gift_buyable(g, require_limited=True, require_stock=True) and self.is_gift_affordable(g)
        ]
        
        if not buyable_gifts:
            return None
            
        # Sort by price (descending) and return the most expensive
        return max(buyable_gifts, key=lambda g: getattr(g, 'stars', 0) or 0)
    
    async def buy_gift(self, client: TelegramClient, gift_id: int) -> bool:
        """Buy a specific gift by ID"""
        try:
            me = await client.get_me()
            peer = types.InputPeerUser(user_id=me.id, access_hash=me.access_hash)
            
            invoice = types.InputInvoiceStarGift(gift_id=gift_id, peer=peer)
            
            # Get payment form
            pf = await client(functions.payments.GetPaymentFormRequest(invoice=invoice))
            
            # Pay with stars
            res = await client(functions.payments.SendStarsFormRequest(
                form_id=pf.form_id,
                invoice=invoice
            ))
            
            print(f"[SUCCESS] Gift {gift_id} purchased successfully!")
            return True
            
        except FloodWaitError as e:
            print(f"[FLOOD_WAIT] Need to wait {e.seconds}s before buying")
            return False
        except RPCError as e:
            print(f"[RPC ERROR] {e.__class__.__name__}: {e}")
            return False
        except Exception as e:
            print(f"[UNEXPECTED] {type(e).__name__}: {e}")
            return False
    
    async def autobuy_loop(self, client: TelegramClient):
        """Main autobuy loop that continuously monitors for gifts"""
        print(f"🤖 Autobuy enabled with balance: {self.balance}⭐")
        print("Monitoring for limited gifts in stock...")
        
        while self.autobuy_enabled:
            try:
                res = await client(functions.payments.GetStarGiftsRequest(hash=self.current_hash))
                print(f"[{time.strftime('%H:%M:%S')}] Recieved response from telegram")
                
                if isinstance(res, types.payments.StarGifts):
                    # Update received
                    self.current_hash = getattr(res, "hash", 0) or 0
                    gifts = getattr(res, "gifts", []) or []
                    
                    # Update cache
                    for gift in gifts:
                        self.gifts_cache[gift.id] = gift
                    
                    # Always show updated gift list
                    print(f"\n[{time.strftime('%H:%M:%S')}] 📦 Gift list updated (count={len(gifts)})")
                    print("=" * 80)
                    
                    # Show all gifts with their status
                    for i, gift in enumerate(gifts, 1):
                        # Determine gift status
                        manually_buyable = self.is_gift_buyable(gift, require_limited=False, require_stock=False) and self.is_gift_affordable(gift)
                        autobuy_buyable = self.is_gift_buyable(gift, require_limited=True, require_stock=True) and self.is_gift_affordable(gift)
                        
                        if autobuy_buyable:
                            status = "🟢 AUTO+MANUAL"
                        elif manually_buyable:
                            status = "🟡 MANUAL ONLY"
                        else:
                            status = "🔴 NOT BUYABLE"
                            
                        affordable = "✅" if self.is_gift_affordable(gift) else "❌"
                        print(f"{i:2d}. {status} {affordable} {self.describe_gift(gift)}")
                    
                    print("=" * 80)
                    print(f"💰 Your balance: {self.balance}⭐")
                    
                    # Try to find and buy the best gift
                    best_gift = self.find_best_gift(gifts)
                    if best_gift:
                        print(f"\n🎯 Found buyable gift: {self.describe_gift(best_gift)}")
                        print(f"💰 Attempting to buy gift {best_gift.id} for {getattr(best_gift, 'stars', 0)}⭐")
                        
                        if await self.buy_gift(client, best_gift.id):
                            # Update balance after successful purchase
                            price = getattr(best_gift, 'stars', 0) or 0
                            self.balance -= price
                            print(f"💳 New balance: {self.balance}⭐")
                            
                            # Check if we can afford any more gifts
                            if self.balance <= 0:
                                print("💸 Balance depleted, stopping autobuy")
                                self.autobuy_enabled = False
                                break
                        else:
                            print("❌ Failed to buy gift, continuing to monitor...")
                    else:
                        print("\n🔍 No buyable gifts found in current list")
                    
                    self.next_interval = BASE_POLL_INTERVAL
                
                await asyncio.sleep(self.next_interval)
                
            except FloodWaitError as e:
                wait = max(e.seconds, int(self.next_interval * 2))
                wait = min(wait, 60)
                print(f"[FLOOD_WAIT] Pausing {wait}s...")
                await asyncio.sleep(wait)
                self.next_interval = min(max(self.next_interval * 1.5, BASE_POLL_INTERVAL), MAX_POLL_INTERVAL)
                
            except RPCError as e:
                print(f"[RPC ERROR] {e.__class__.__name__}: {e}")
                self.next_interval = min(max(self.next_interval * 1.25, BASE_POLL_INTERVAL), MAX_POLL_INTERVAL)
                await asyncio.sleep(self.next_interval)
                
            except Exception as e:
                print(f"[UNEXPECTED] {type(e).__name__}: {e}")
                self.next_interval = min(max(self.next_interval * 1.25, BASE_POLL_INTERVAL), MAX_POLL_INTERVAL)
                await asyncio.sleep(self.next_interval)
    
    async def list_gifts(self, client: TelegramClient):
        """List all available gifts"""
        try:
            res = await client(functions.payments.GetStarGiftsRequest(hash=0))
            gifts = getattr(res, "gifts", []) or []
            
            print(f"\n📦 Available Gifts (Total: {len(gifts)})")
            print("=" * 80)
            
            for i, gift in enumerate(gifts, 1):
                # For listing, show if gift is buyable manually (no limited restriction, no stock check)
                manually_buyable = self.is_gift_buyable(gift, require_limited=False, require_stock=False) and self.is_gift_affordable(gift)
                autobuy_buyable = self.is_gift_buyable(gift, require_limited=True, require_stock=True) and self.is_gift_affordable(gift)
                
                if autobuy_buyable:
                    status = "🟢 AUTO+MANUAL"
                elif manually_buyable:
                    status = "🟡 MANUAL ONLY"
                else:
                    status = "🔴 NOT BUYABLE"
                    
                affordable = "✅" if self.is_gift_affordable(gift) else "❌"
                print(f"{i:2d}. {status} {affordable} {self.describe_gift(gift)}")
            
            print("=" * 80)
            print(f"💰 Your balance: {self.balance}⭐")
            
        except Exception as e:
            print(f"[ERROR] Failed to list gifts: {e}")
    
    async def buy_gift_by_id(self, client: TelegramClient, gift_id: int):
        """Buy a specific gift by ID"""
        try:
            # First check if gift exists and is buyable
            res = await client(functions.payments.GetStarGiftsRequest(hash=0))
            gifts = getattr(res, "gifts", []) or []
            
            target_gift = None
            for gift in gifts:
                if gift.id == gift_id:
                    target_gift = gift
                    break
            
            if not target_gift:
                print(f"❌ Gift with ID {gift_id} not found")
                return
            
            print(f"🎁 Target gift: {self.describe_gift(target_gift)}")
            
            # For manual buy, only check if gift is not sold out (no limited restriction, no stock check)
            if getattr(target_gift, 'sold_out', False):
                print("❌ Gift is sold out")
                return
            
            if not self.is_gift_affordable(target_gift):
                print(f"❌ Gift costs {getattr(target_gift, 'stars', 0)}⭐ but you only have {self.balance}⭐")
                return
            
            print(f"💳 Attempting to buy gift {gift_id}...")
            if await self.buy_gift(client, gift_id):
                price = getattr(target_gift, 'stars', 0) or 0
                self.balance -= price
                print(f"💳 New balance: {self.balance}⭐")
            else:
                print("❌ Purchase failed")
                
        except Exception as e:
            print(f"[ERROR] Failed to buy gift: {e}")
    
    async def start_autobuy(self, client: TelegramClient):
        """Start the autobuy process"""
        if self.autobuy_enabled:
            print("🤖 Autobuy is already running")
            return
        
        self.autobuy_enabled = True
        self.autobuy_task = asyncio.create_task(self.autobuy_loop(client))
        print("🚀 Autobuy started!")
    
    async def stop_autobuy(self):
        """Stop the autobuy process"""
        if not self.autobuy_enabled:
            print("🤖 Autobuy is not running")
            return
        
        self.autobuy_enabled = False
        if self.autobuy_task:
            self.autobuy_task.cancel()
            try:
                await self.autobuy_task
            except asyncio.CancelledError:
                pass
        print("🛑 Autobuy stopped")

async def main():
    """Main CLI interface"""
    parser = argparse.ArgumentParser(description="Telegram Gift Buyer")
    parser.add_argument("command", choices=["list", "buy", "autobuy"], help="Command to execute")
    parser.add_argument("--id", type=int, help="Gift ID for buy command")
    parser.add_argument("--balance", type=int, required=True, help="Your star balance")
    parser.add_argument("--api-id", type=int, required=True, help="Your Telegram API ID")
    parser.add_argument("--api-hash", type=str, required=True, help="Your Telegram API Hash")
    
    args = parser.parse_args()
    
    # Initialize gift buyer
    buyer = GiftBuyer(args.balance)
    
    async with TelegramClient(SESSION, args.api_id, args.api_hash) as client:
        try:
            if args.command == "list":
                await buyer.list_gifts(client)
                
            elif args.command == "buy":
                if not args.id:
                    print("❌ Please specify gift ID with --id")
                    return
                await buyer.buy_gift_by_id(client, args.id)
                
            elif args.command == "autobuy":
                print("🚀 Starting autobuy mode...")
                print("💡 Use Ctrl+C to stop")
                
                # Start autobuy in background
                await buyer.start_autobuy(client)
                
                # Keep main thread alive
                try:
                    while buyer.autobuy_enabled:
                        await asyncio.sleep(1)
                except KeyboardInterrupt:
                    print("\n🛑 Stopping autobuy...")
                    await buyer.stop_autobuy()
                    
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
        except Exception as e:
            print(f"[ERROR] {e}")

if __name__ == "__main__":
    asyncio.run(main())
