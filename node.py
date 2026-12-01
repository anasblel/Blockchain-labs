
import hashlib
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import request as urlrequest

# Mining difficulty: the block hash must start with 4 zeros
DIFFICULTY = 4


# Calculate the hash of a block
def block_hash(block: dict) -> str:
    body = {
        k: block[k]
        for k in ("index", "timestamp", "transactions", "previous_hash", "nonce")
    }
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


# Create the first block of the blockchain
def make_genesis() -> dict:
    block = {
        "index": 0,
        "timestamp": 0,
        "transactions": [],
        "previous_hash": "0" * 64,
        "nonce": 0
    }
    block["hash"] = block_hash(block)
    return block


# Check whether a block correctly follows the previous block
def valid_block(block: dict, previous: dict) -> bool:
    try:
        return (
            block["index"] == previous["index"] + 1
            and block["previous_hash"] == previous["hash"]
            and block["hash"] == block_hash(block)
            and block["hash"].startswith("0" * DIFFICULTY)
        )
    except (KeyError, TypeError):
        return False


# Check every block in a chain
def valid_chain(chain: list) -> bool:
    if not chain or chain[0] != make_genesis():
        return False
    return all(valid_block(chain[i], chain[i - 1]) for i in range(1, len(chain)))


# Send or receive JSON data through HTTP
def http_json(url: str, payload=None, timeout: float = 5.0):
    data, headers = None, {}

    if payload is not None:
        data = json.dumps(payload).encode()
        headers = {"Content-Type": "application/json"}

    req = urlrequest.Request(
        url,
        data=data,
        headers=headers,
        method="POST" if payload is not None else "GET"
    )

    with urlrequest.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read())



# Represents one blockchain node
class Node:
    def __init__(self, port: int):
        self.url = f"http://127.0.0.1:{port}"

        # Every node starts with its own genesis block
        self.chain = [make_genesis()]

        # Transactions waiting to be mined
        self.mempool = []

        # Other nodes in the network
        self.peers = set()

        # Protect shared data when multiple threads access it
        self.lock = threading.RLock()

    # Send information to all connected peers
    def broadcast(self, path: str, payload: dict) -> None:
        for peer in list(self.peers):
            threading.Thread(
                target=self._send,
                args=(peer + path, payload),
                daemon=True
            ).start()

    # Send JSON data to another node
    @staticmethod
    def _send(url: str, payload: dict) -> None:
        try:
            http_json(url, payload)
        except Exception:
            pass  # A peer may be offline

    # Add a transaction to the mempool
    def add_transaction(self, tx: dict) -> bool:
        with self.lock:
            # Generate an ID if the transaction has none
            if "id" not in tx:
                tx["id"] = hashlib.sha256(
                    f"{tx['sender']}{tx['receiver']}{tx['amount']}{time.time_ns()}".encode()
                ).hexdigest()[:16]

            # Check transactions already known by this node
            known = {t["id"] for t in self.mempool}
            known |= {
                t["id"]
                for b in self.chain
                for t in b["transactions"]
            }

            # Ignore duplicates to prevent gossip loops
            if tx["id"] in known:
                return False

            self.mempool.append(tx)

        # Share the new transaction with peers
        self.broadcast("/transactions", tx)
        return True

    # Mine a new block
    def mine(self) -> dict:
        with self.lock:
            previous = self.chain[-1]

            # Create the mining reward transaction
            coinbase = {
                "id": f"coinbase-{previous['index'] + 1}-{self.url}",
                "sender": "network",
                "receiver": self.url,
                "amount": 50
            }

            # Prepare the new block
            block = {
                "index": previous["index"] + 1,
                "timestamp": time.time(),
                "transactions": [coinbase] + list(self.mempool),
                "previous_hash": previous["hash"],
                "nonce": 0
            }

            # Find a hash starting with four zeros
            while True:
                block["hash"] = block_hash(block)

                if block["hash"].startswith("0" * DIFFICULTY):
                    break

                block["nonce"] += 1

            # Add the mined block to the chain
            self.chain.append(block)
            self.mempool = []

        # Share the block with other nodes
        self.broadcast("/blocks", block)
        return block

    # Process a block received from another node
    def receive_block(self, block: dict) -> str:
        with self.lock:
            # Ignore blocks already in the chain
            if any(b["hash"] == block.get("hash") for b in self.chain):
                return "known"

            tip = self.chain[-1]

            # Accept a valid block that extends our chain
            if valid_block(block, tip):
                self.chain.append(block)

                # Remove transactions included in this block
                included = {t["id"] for t in block["transactions"]}
                self.mempool = [
                    t for t in self.mempool if t["id"] not in included
                ]
                decision = "accepted"

            # A higher block may mean we are behind or on a fork
            elif isinstance(block.get("index"), int) and block["index"] > tip["index"]:
                decision = "behind"
            else:
                return "rejected"

        if decision == "accepted":
            self.broadcast("/blocks", block)
            return "accepted"

        return "resolved" if self.resolve() else "rejected"

    # Adopt the longest valid chain from our peers
    def resolve(self) -> bool:
        best, best_len = None, len(self.chain)

        for peer in list(self.peers):
            try:
                data = http_json(peer + "/chain")
            except Exception:
                continue

            if data["length"] > best_len and valid_chain(data["chain"]):
                best, best_len = data["chain"], data["length"]

        if best is None:
            return False

        with self.lock:
            # Save transactions from the old chain
            old_txs = [
                t for b in self.chain for t in b["transactions"]
                if not t["id"].startswith("coinbase")
            ]

            # Replace our chain with the longer valid chain
            self.chain = best

            on_chain = {
                t["id"] for b in self.chain for t in b["transactions"]
            }
            pending = {t["id"] for t in self.mempool}

            # Return transactions from discarded blocks to the mempool
            for tx in old_txs:
                if tx["id"] not in on_chain and tx["id"] not in pending:
                    self.mempool.append(tx)

            # Remove transactions already included in the new chain
            self.mempool = [
                t for t in self.mempool if t["id"] not in on_chain
            ]

        return True


# --------------------------------------------------------------------- HTTP server

# Create the HTTP request handler for this node
def make_handler(node: Node):

    class Handler(BaseHTTPRequestHandler):

        # Keep the terminal output clean
        def log_message(self, *args):
            pass

        # Send a JSON response
        def _reply(self, payload, status=200):
            body = json.dumps(payload).encode()

            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        # Read JSON data sent by another node
        def _body(self):
            length = int(self.headers.get("Content-Length", 0))
            return json.loads(self.rfile.read(length) or b"{}")

        # Handle GET requests
        def do_GET(self):

            if self.path == "/chain":
                with node.lock:
                    self._reply({
                        "length": len(node.chain),
                        "chain": node.chain
                    })

            elif self.path == "/mempool":
                with node.lock:
                    self._reply({"mempool": node.mempool})

            elif self.path == "/peers":
                self._reply({"peers": sorted(node.peers)})

            elif self.path == "/resolve":
                self._reply({
                    "replaced": node.resolve(),
                    "length": len(node.chain)
                })

            else:
                self._reply({"error": "not found"}, 404)

        # Handle POST requests
        def do_POST(self):
            data = self._body()

            if self.path == "/transactions":
                self._reply({
                    "added": node.add_transaction(data)
                })

            elif self.path == "/mine":
                self._reply(node.mine())

            elif self.path == "/blocks":
                self._reply({
                    "result": node.receive_block(data)
                })

            elif self.path == "/peers":
                with node.lock:
                    if data.get("replace"):
                        node.peers = set()

                    node.peers |= set(data.get("peers", []))
                    node.peers.discard(node.url)

                self._reply({"peers": sorted(node.peers)})

            else:
                self._reply({"error": "not found"}, 404)

    return Handler


# Start one blockchain node
if __name__ == "__main__":

    # Read the port number from the command line
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5001

    node = Node(port)

    # Start the local HTTP server
    server = ThreadingHTTPServer(
        ("127.0.0.1", port),
        make_handler(node)
    )

    print(f"Node listening on {node.url} (Ctrl+C to stop)")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
