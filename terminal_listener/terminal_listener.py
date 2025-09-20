#!/usr/bin/env python3
"""
Terminal Message Listener
Run this script in a terminal to receive messages from your Django app via NATS
"""

import asyncio
import json
import signal
import sys
from datetime import datetime
from nats.aio.client import Client as NATS

class TerminalListener:
    def __init__(self, nats_url="nats://127.0.0.1:4222", terminal_id="default"):
        self.nc = NATS()
        self.nats_url = nats_url
        self.terminal_id = terminal_id
        self.running = True
        
    async def connect(self):
        """Connect to NATS server"""
        try:
            await self.nc.connect(self.nats_url)
            print(f"🔗 Connected to NATS at {self.nats_url}")
            print(f"📱 Terminal ID: {self.terminal_id}")
            print("=" * 50)
            return True
        except Exception as e:
            print(f"❌ Failed to connect to NATS: {e}")
            return False
    
    async def message_handler(self, msg):
        """Handle incoming messages"""
        subject = msg.subject
        try:
            # Try to parse as JSON first
            try:
                data = json.loads(msg.data.decode())
                message = self.format_json_message(data)
            except json.JSONDecodeError:
                # If not JSON, treat as plain text
                message = msg.data.decode()
            
            # Display the message with timestamp and subject
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"[{timestamp}] 📨 {subject}")
            print(f"└─ {message}")
            print()
            
        except Exception as e:
            print(f"❌ Error processing message from {subject}: {e}")
    
    def format_json_message(self, data):
        """Format JSON data for terminal display"""
        if isinstance(data, dict):
            if "type" in data:
                # Handle structured messages
                if data["type"] == "command_result":
                    return f"Command: {data.get('command', 'N/A')} | Result: {data.get('result', 'N/A')}"
                else:
                    return f"Type: {data['type']} | Data: {json.dumps({k: v for k, v in data.items() if k != 'type'})}"
            else:
                # Handle regular JSON objects
                return json.dumps(data, indent=2)
        else:
            return str(data)
    
    async def subscribe_to_channels(self):
        """Subscribe to relevant NATS subjects"""
        channels = [
            f"terminal.{self.terminal_id}",           # Direct messages to this terminal
            f"terminal.{self.terminal_id}.results",   # Command results for this terminal
            "terminal.notifications",                  # Broadcast notifications
            "terminal.item_added",                    # Your specific use case
            "item_added",                             # Backward compatibility
        ]
        
        for channel in channels:
            await self.nc.subscribe(channel, cb=self.message_handler)
            print(f"🎧 Subscribed to: {channel}")
        
        print("=" * 50)
        print("Ready to receive messages!")
        print("Press Ctrl+C to exit")
        print("=" * 50)
    
    async def run(self):
        if not await self.connect():
            return
        
        await self.subscribe_to_channels()
        
        # Keep the listener running
        try:
            while self.running:
                await asyncio.sleep(0.1)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down terminal listener...")
        finally:
            await self.nc.close()
            print("👋 Terminal listener stopped")

def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully"""
    print("\n🛑 Received interrupt signal...")
    sys.exit(0)

async def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Terminal Message Listener for NATS")
    parser.add_argument("--nats-url", default="nats://127.0.0.1:4222", help="NATS server URL")
    parser.add_argument("--terminal-id", default="default", help="Terminal ID")
    
    args = parser.parse_args()
    
    # Set up signal handling
    signal.signal(signal.SIGINT, signal_handler)
    
    print("🚀 Starting Terminal Message Listener")
    print(f"🔗 NATS URL: {args.nats_url}")
    print(f"📱 Terminal ID: {args.terminal_id}")
    print()
    
    listener = TerminalListener(args.nats_url, args.terminal_id)
    await listener.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)