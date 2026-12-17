# Part 30 of ztna.py - Cross-device real-time notification server for GUI events
# Not a standalone module: ztna.py runs every part in order in one shared namespace, so names
# defined in earlier parts are used here without imports. See ztna_lab/README.md.
# pyright: reportUndefinedVariable=false

"""
Cross-Device Notification System
=================================

This module implements a WebSocket-based pub-sub notification server that broadcasts
GUI events to all connected clients (Manager Console, Employee Portal) across different devices.

Architecture:
- Notification server runs on a configurable port (default 7781)
- All GUIs connect as WebSocket clients
- When an event happens (alert, login, etc.), it's broadcast to ALL connected clients
- Clients receive real-time notifications regardless of which device triggered the event

Environment Variables:
- ZTNA_NOTIFICATION_SERVER_ENABLED: "1" to enable, "0" to disable (default: "1")
- ZTNA_NOTIFICATION_SERVER_HOST: Host to bind (default: "127.0.0.1")
- ZTNA_NOTIFICATION_SERVER_PORT: Port to bind (default: "7781")
"""

import asyncio
import websockets
import websockets.sync.client
import threading
import json
from typing import Set

# Global state for notification server
_notification_clients: Set = set()
_notification_server = None
_notification_server_task = None
_notification_event_loop = None
_notification_server_thread = None

def _get_notification_config():
    """Get notification server configuration from environment"""
    return {
        'enabled': os.environ.get('ZTNA_NOTIFICATION_SERVER_ENABLED', '1') == '1',
        'host': os.environ.get('ZTNA_NOTIFICATION_SERVER_HOST', '127.0.0.1'),
        'port': int(os.environ.get('ZTNA_NOTIFICATION_SERVER_PORT', '7781')),
    }

async def _notification_handler(websocket):
    """Handle a new WebSocket client connection"""
    # In newer websockets versions, path is not passed as argument
    # but can be accessed via websocket.request.path if needed
    client_id = f"{websocket.remote_address[0]}:{websocket.remote_address[1]}"
    logger.info(f"Notification client connected: {client_id}")
    
    # Register client
    _notification_clients.add(websocket)
    
    try:
        # Send welcome message
        await websocket.send(json.dumps({
            'type': 'connected',
            'client_id': client_id,
            'timestamp': time.time()
        }))
        
        # Keep connection alive and handle incoming messages
        async for message in websocket:
            # Clients can send ping to keep alive
            if message == 'ping':
                await websocket.send('pong')
            # Clients can request server status
            elif message == 'status':
                await websocket.send(json.dumps({
                    'type': 'status',
                    'connected_clients': len(_notification_clients),
                    'timestamp': time.time()
                }))
    except websockets.exceptions.ConnectionClosed:
        logger.info(f"Notification client disconnected: {client_id}")
    except Exception as e:
        logger.error(f"Notification handler error for {client_id}: {e}")
    finally:
        # Unregister client
        _notification_clients.discard(websocket)
        logger.info(f"Notification client removed: {client_id} ({len(_notification_clients)} remaining)")

async def _broadcast_notification_async(event_data):
    """Broadcast an event to all connected WebSocket clients"""
    if not _notification_clients:
        return
    
    message = json.dumps(event_data)
    
    # Send to all connected clients
    disconnected = set()
    for client in _notification_clients:
        try:
            await client.send(message)
        except websockets.exceptions.ConnectionClosed:
            disconnected.add(client)
        except Exception as e:
            logger.error(f"Error broadcasting to client: {e}")
            disconnected.add(client)
    
    # Remove disconnected clients
    for client in disconnected:
        _notification_clients.discard(client)

def broadcast_notification(event_data):
    """
    Broadcast a notification event to all connected GUI clients.
    
    This is called from the main thread. It schedules the async broadcast
    on the notification server's event loop.
    
    Args:
        event_data: Dictionary containing event details (kind, payload, etc.)
    """
    if not _notification_event_loop or _notification_event_loop.is_closed():
        return
    
    # Schedule the broadcast on the event loop
    asyncio.run_coroutine_threadsafe(
        _broadcast_notification_async(event_data),
        _notification_event_loop
    )

async def _run_notification_server(host, port):
    """Run the WebSocket notification server"""
    global _notification_server
    
    try:
        _notification_server = await websockets.serve(
            _notification_handler,
            host,
            port,
            ping_interval=20,
            ping_timeout=10
        )
        logger.info(f"Notification server started on ws://{host}:{port}")
        
        # Keep server running
        await asyncio.Future()  # Run forever
        
    except Exception as e:
        logger.error(f"Notification server error: {e}")
        raise

def _notification_server_thread_target(host, port):
    """Target function for notification server thread"""
    global _notification_event_loop
    
    # Create new event loop for this thread
    _notification_event_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(_notification_event_loop)
    
    try:
        # Run the server
        _notification_event_loop.run_until_complete(
            _run_notification_server(host, port)
        )
    except Exception as e:
        logger.error(f"Notification server thread error: {e}")
    finally:
        _notification_event_loop.close()

def start_notification_server():
    """Start the cross-device notification server"""
    global _notification_server_thread
    
    config = _get_notification_config()
    
    if not config['enabled']:
        logger.info("Notification server disabled (ZTNA_NOTIFICATION_SERVER_ENABLED=0)")
        return
    
    # Check if already running
    if _notification_server_thread and _notification_server_thread.is_alive():
        logger.warning("Notification server already running")
        return
    
    # Start server in background thread
    _notification_server_thread = threading.Thread(
        target=_notification_server_thread_target,
        args=(config['host'], config['port']),
        name="NotificationServer",
        daemon=True
    )
    _notification_server_thread.start()
    
    # Give it a moment to start
    time.sleep(0.5)
    
    logger.info(f"Notification server thread started (ws://{config['host']}:{config['port']})")

def stop_notification_server():
    """Stop the notification server"""
    global _notification_server, _notification_event_loop, _notification_server_thread
    
    if _notification_event_loop and not _notification_event_loop.is_closed():
        # Close all client connections
        if _notification_clients:
            asyncio.run_coroutine_threadsafe(
                asyncio.gather(*[client.close() for client in _notification_clients]),
                _notification_event_loop
            )
        
        # Stop the server
        if _notification_server:
            _notification_server.close()
        
        # Stop the event loop
        _notification_event_loop.call_soon_threadsafe(_notification_event_loop.stop)
    
    # Wait for thread to finish
    if _notification_server_thread and _notification_server_thread.is_alive():
        _notification_server_thread.join(timeout=5)
    
    _notification_server = None
    _notification_event_loop = None
    _notification_server_thread = None
    _notification_clients.clear()
    
    logger.info("Notification server stopped")

# Enhanced publish_gui_event to also broadcast over network
_original_publish_gui_event = publish_gui_event

def publish_gui_event_with_broadcast(kind, **payload):
    """
    Enhanced version of publish_gui_event that also broadcasts to network clients.
    
    This replaces the original publish_gui_event and:
    1. Publishes to local in-process queue (original behavior)
    2. Broadcasts to all connected WebSocket clients (new cross-device behavior)
    """
    # Call original function for local queue
    _original_publish_gui_event(kind, **payload)
    
    # Broadcast to network clients
    config = _get_notification_config()
    if config['enabled']:
        event_data = {
            'kind': str(kind),
            'timestamp': time.time(),
            **payload
        }
        broadcast_notification(event_data)

# Replace the global publish_gui_event function
globals()['publish_gui_event'] = publish_gui_event_with_broadcast


# Client-side notification receiver for GUIs
class NotificationClient:
    """
    WebSocket client for receiving cross-device notifications in GUIs.
    
    Usage in GUI code:
        client = NotificationClient(on_event_callback)
        client.start()
        # ... later ...
        client.stop()
    """
    
    def __init__(self, on_event_callback, auto_reconnect=True):
        """
        Initialize notification client.
        
        Args:
            on_event_callback: Function called with event data when notification received
            auto_reconnect: Whether to automatically reconnect on disconnection
        """
        self.on_event = on_event_callback
        self.auto_reconnect = auto_reconnect
        self.running = False
        self.ws = None
        self.thread = None
        
        config = _get_notification_config()
        self.url = f"ws://{config['host']}:{config['port']}"
        self.enabled = config['enabled']
    
    def start(self):
        """Start receiving notifications"""
        if not self.enabled:
            logger.info("Notification client disabled (server not enabled)")
            return
        
        if self.running:
            logger.warning("Notification client already running")
            return
        
        self.running = True
        self.thread = threading.Thread(
            target=self._run,
            name="NotificationClient",
            daemon=True
        )
        self.thread.start()
        logger.info(f"Notification client started (connecting to {self.url})")
    
    def stop(self):
        """Stop receiving notifications"""
        self.running = False
        
        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
        
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)
        
        logger.info("Notification client stopped")
    
    def _run(self):
        """Background thread that maintains WebSocket connection"""
        while self.running:
            try:
                # Try to connect
                self.ws = websockets.sync.client.connect(
                    self.url,
                    ping_interval=20,
                    ping_timeout=10,
                    close_timeout=5
                )
                
                logger.info(f"Notification client connected to {self.url}")
                
                # Receive messages
                for message in self.ws:
                    if not self.running:
                        break
                    
                    try:
                        # Parse and handle event
                        event_data = json.loads(message)
                        
                        # Skip internal messages
                        if event_data.get('type') in ('connected', 'status'):
                            continue
                        
                        # Call event handler
                        self.on_event(event_data)
                        
                    except json.JSONDecodeError:
                        logger.warning(f"Invalid JSON received: {message}")
                    except Exception as e:
                        logger.error(f"Error handling notification: {e}")
                
            except Exception as e:
                if self.running:
                    logger.warning(f"Notification client disconnected: {e}")
                    if self.auto_reconnect:
                        logger.info("Reconnecting in 3 seconds...")
                        time.sleep(3)
                    else:
                        break
                else:
                    break
            finally:
                if self.ws:
                    try:
                        self.ws.close()
                    except Exception:
                        pass
                    self.ws = None
        
        logger.info("Notification client thread ended")
