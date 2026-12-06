# Sprint 5: Degraded Network Analysis and Stateful Reconnection

![Link conditions for Gi0/3](link_conditions_gi0_3.png)

*Link conditions for Gi0/3*

## 1. TCP Retransmissions

The previously analyzed `Sprint_5_degraded_network.pcap` capture contains two reported retransmission events.

| Original frame | Retransmitted frame | Game payload | Retransmission interval |
|---|---|---|---|
| 15 | 17 | STATE_UPDATE | 911.911 ms |
| 27 | 28 | MOVE | 860.612 ms |

The retransmitted segments have the same sequence numbers and payload lengths as their original transmissions. TCP retransmission provides reliable delivery despite missing acknowledgments or packet loss, but introduces additional gameplay latency. The capture alone does not establish whether data or acknowledgments were lost.

**Annotation:** Highlight frames 17 and 28 in red. Identify frames 15 and 27 as the original transmissions.

## 2. Repeated ACKs and Out-of-Order Segments

| Frame | Capture time (s) | Raw ACK number | Description |
|---|---|---|---|
| 16 | 14.976424 | 501386287 | Original acknowledgment |
| 17 | 15.886721 | — | Retransmitted state update |
| 18 | 15.887574 | 501386287 | Repeated acknowledgment |

Frames 16 and 18 contain the same acknowledgment number. This illustrates repeated cumulative acknowledgment following retransmission. TCP can recognize previously received bytes without delivering duplicate game messages to the application.

No clear out-of-order segment or three-duplicate-ACK sequence establishing Fast Retransmit was identified in the earlier analysis. Identical ACK numbers alone do not prove Wireshark will classify a frame as a duplicate ACK or that a sequence gap occurred.

**Annotation:** Highlight frames 16 and 18 in yellow and label their matching ACK numbers.

## 3. TCP Timeouts and Delay Analysis

| MOVE frame | STATE_UPDATE frame | Application response delay |
|---|---|---|
| 14 | 15 | 284.568 ms |
| 21 | 22 | 318.556 ms |
| 27 | 29 | 925.758 ms |
| 35 | 37 | 322.377 ms |
| 55 | 56 | 287.971 ms |
| 60 | 61 | 287.834 ms |
| 66 | 67 | 292.923 ms |

- Average response delay: 388.6 ms.
- Maximum response delay: 925.758 ms.
- Response delays excluding the longest sample: approximately 284–323 ms.

Frame 28 retransmits the MOVE originally sent in frame 27 after 860.612 ms. Frame 29 carries the subsequent state update, resulting in a total response delay of 925.758 ms. This is consistent with a timeout-driven retransmission, although the sender's internal timer cannot be confirmed from these observations alone.

These measurements are application-level response delays, including network and server processing time, rather than pure TCP acknowledgment RTT measurements.

**Annotation:** Highlight frames 27–29 in blue and label both the retransmission interval and total response delay.

## 4. Stateful Reconnection Console Logs

**SIMULATED EXAMPLE — not an actual execution log.** The following illustrative transcript demonstrates the expected behavior of the proposed reconnection implementation. Log wording and payload fields may differ from the actual programs. Times, room ID, scores and moves are illustrative. Replace or supplement this section with genuine terminal output for execution-evidence requirements.

### 4.1 Server terminal

```text
$ python3 server.py -p 8080
[14:00:00] Listening on 0.0.0.0:8080
[14:00:02] CONNECT alias=Alice
[14:00:04] CONNECT alias=Bob
[14:00:04] GAME_START room=room-1 X=Alice O=Bob
[14:00:20] Round 1 complete: Alice wins
[14:00:20] SCORE_UPDATE Alice=1 Bob=0
[14:00:21] GAME_START round=2 turn=X
[14:00:23] MOVE Alice position=0 accepted
[14:00:23] STATE_UPDATE board=X........ turn=O
[14:00:25] MOVE Bob position=4 accepted
[14:00:25] STATE_UPDATE board=X...O.... turn=X
[14:00:27] MOVE Alice position=1 accepted
[14:00:27] STATE_UPDATE board=XX..O.... turn=O
[14:00:29] ConnectionResetError: connection reset by peer (Bob)
[14:00:29] Bob marked TEMPORARILY_DISCONNECTED
[14:00:29] Room room-1 retained in memory; gameplay paused
[14:00:29] Preserved round=2 board=XX..O.... turn=O
[14:00:29] Preserved scores Alice=1 Bob=0
[14:00:29] Grace period=60 seconds; expires at 14:01:29
[14:00:29] PLAYER_DISCONNECTED sent to Alice
[14:00:44] CONNECT alias=Bob
[14:00:44] Returning player recognized; new socket attached
[14:00:44] Grace timer cancelled (15 seconds elapsed)
[14:00:44] STATE_RESUME sent to Alice and Bob
[14:00:44] Restored round=2 board=XX..O.... turn=O
[14:00:44] Restored scores Alice=1 Bob=0
[14:00:44] Gameplay resumed
[14:00:47] MOVE Bob position=8 accepted
[14:00:47] STATE_UPDATE board=XX..O...O turn=X
```

### 4.2 Client 1 terminal (Alice)

```text
$ python3 client.py -i 127.0.0.1 -p 8080 -n Alice
[14:00:27] STATE_UPDATE — Round 2
 X | X | 2
---+---+---
 3 | O | 5
---+---+---
 6 | 7 | 8
Scores: Alice 1 | Bob 0
Waiting for Bob (O)...
[14:00:29] PLAYER_DISCONNECTED: Bob
Game paused. Waiting up to 60 seconds for reconnection.
[14:00:44] STATE_RESUME — Bob reconnected
 X | X | 2
---+---+---
 3 | O | 5
---+---+---
 6 | 7 | 8
Scores: Alice 1 | Bob 0
Waiting for Bob (O)...
[14:00:47] STATE_UPDATE
 X | X | 2
---+---+---
 3 | O | 5
---+---+---
 6 | 7 | O
Your turn (X).
```

### 4.3 Client 2 terminal (Bob)

```text
$ python3 client.py -i 127.0.0.1 -p 8080 -n Bob
[14:00:27] STATE_UPDATE — Round 2
 X | X | 2
---+---+---
 3 | O | 5
---+---+---
 6 | 7 | 8
Scores: Alice 1 | Bob 0
Your turn (O).
[14:00:29] Connection interrupted; client session terminated

$ python3 client.py -i 127.0.0.1 -p 8080 -n Bob
[14:00:44] Connected to server
[14:00:44] STATE_RESUME — existing session restored
 X | X | 2
---+---+---
 3 | O | 5
---+---+---
 6 | 7 | 8
Scores: Alice 1 | Bob 0
Your turn (O).
Enter position: 8
[14:00:47] STATE_UPDATE
 X | X | 2
---+---+---
 3 | O | 5
---+---+---
 6 | 7 | O
Waiting for Alice (X)...
```

### 4.4 Expected state preservation

| State attribute | Before disconnect | Immediately after reconnect |
|---|---|---|
| Room | room-1 | room-1 |
| Round | 2 | 2 |
| Board | XX..O.... | XX..O.... |
| Active turn | Bob (O) | Bob (O) |
| Alice score | 1 | 1 |
| Bob score | 0 | 0 |

The simulated scenario illustrates that a socket reset does not automatically cause a forfeit. The server retains the session, recognizes the returning alias within the grace period, and broadcasts STATE_RESUME to both clients. Bob then completes the pending turn without resetting the board or scores.

## 5. Architectural Model Selection (Threads vs. Selectors)

### 5.1 Selected model: Multi-threading

The server uses a blocking IPv4 TCP listener and creates a daemon `threading.Thread` for each accepted client. Each worker maintains its own receive buffer, extracts newline-delimited JSON messages, and passes complete messages to the server's finite state machine. Blocking `recv()` allows an idle client to wait without continuously polling. This model was selected because the game is primarily I/O-bound, has two players per room, and requires relatively little computation per move.

The server maintains authoritative shared state in its game dictionary, connected peer set, suspended-player dictionary, and FIFO matchmaking deque. Each game holds its board, active turn, scores, round, and state version. A global `threading.Lock` serializes message processing, state mutation, matchmaking, disconnect handling, and timer expiration. Each peer also has a send lock to prevent concurrent writes from interleaving JSON frames. The lock order is shared server lock followed by peer send lock when dispatching messages. The client uses a background receive thread so incoming updates can be processed while the user enters commands.

Reconnection uses `threading.Timer` to enforce the 60-second grace period. The timer callback acquires the same shared lock as client workers; it checks whether the suspended peer is still current before removing an expired room. A returning player cancels the timer and replaces the old peer in the existing game, preserving board, scores, and turn order.

### 5.2 Technical trade-offs

| Criterion | Threading (selected) | Non-blocking select/selectors (alternative) |
|---|---|---|
| Resource overhead | One worker thread per connection, with stack and scheduling overhead; suspended players also have timers. | One event loop can handle many sockets with fewer threads, but needs per-connection buffers and pending-write state. |
| Context switching | OS schedules workers as they block or become runnable; overhead grows with connection count. | Fewer thread context switches; readiness events are dispatched sequentially. |
| Synchronization | Global mutex protects shared state; per-peer mutex protects socket writes. The matchmaking deque is accessed under the shared lock. | A single event-loop owner can mutate game state without mutexes; queues or locks may still be needed if background workers are introduced. |
| State isolation | Receive buffers are worker-local, but game objects are shared and require explicit synchronization. | Per-socket state can be stored in selector registrations; game state remains logically shared but is mutated by one thread. |
| Implementation complexity | Straightforward blocking reads and writes, with explicit locking and timer callbacks. | Requires non-blocking sockets, readiness registration, partial-write handling, output buffering, and deadline scheduling. |
| Scalability | Suitable for small classroom deployments; thread overhead and global lock contention limit large deployments. | Generally better suited to large numbers of mostly idle connections; `DefaultSelector` chooses an available OS readiness mechanism. |
| Slow clients | Blocking `sendall()` under the shared lock can delay other rooms and timer callbacks. | Non-blocking writes and bounded output queues can isolate slow clients, provided backpressure is handled correctly. |

Python's conventional GIL limits parallel execution of CPU-bound Python code, but blocking socket I/O can release it, making threads a reasonable choice for this I/O-oriented game. The current implementation favors simplicity and ordered state broadcasts over maximum throughput. It does not use a dedicated outbound message queue: a possible improvement is to enqueue immutable, versioned snapshots under the state lock and send them through per-peer FIFO queues outside that lock. Bounded queues and socket write deadlines would help prevent slow clients from blocking unrelated games. These are proposed improvements, not implemented features. No scalability benchmark was performed.

## 6. Library Choices and Rationale

The following table is based on the imports in the current reconnection versions of `server.py` and `client.py`. All application dependencies are Python standard-library modules.

| Library | Used in | Purpose and rationale |
|---|---|---|
| `socket` | Server and client | Provides IPv4 TCP sockets, listening, accepting connections, sending and receiving bytes, socket shutdown, and client DNS resolution through `gethostbyname()`. TCP provides ordered, reliable byte delivery within a connection. |
| `argparse` | Server and client | Implements CLI help (`-h`), required port (`-p`), client hostname (`-i`), and optional player alias (`-n`). Provides consistent argument parsing without external dependencies. |
| `threading` | Server and client | Supplies server worker threads, mutex locks, and reconnection timers; the client uses a receive thread, send lock, and `Event` for notification. Supports concurrent I/O and synchronized game state. |
| `json` | Server and client | Serializes and deserializes custom protocol messages containing `type`, `game_id`, `player_id`, and `payload`. Newline delimiters and receive buffers supply framing because TCP does not preserve message boundaries. |
| `sys` | Client | Uses `sys.exit(1)` to terminate cleanly with a nonzero status after DNS or connection failures. |
| `uuid` | Server | Generates game-room identifiers using a shortened UUID4 hexadecimal string. Separates sessions for matchmaking and state updates; shortened identifiers are not guaranteed collision-free. |
| `collections` (`deque`) | Server | Provides FIFO matchmaking with efficient append and removal from the front. Access is coordinated by the shared server lock. |
| `hashlib` | Client | Derives a stable player identifier from the case-folded alias using SHA-256, enabling the same alias to reconnect to an existing session. This is identification, not authentication. |

### 6.1 Libraries evaluated but not used

| Library | Rationale |
|---|---|
| `select` | Provides readiness polling for multiple sockets; not required because the selected architecture uses blocking worker threads. |
| `selectors` | Provides a higher-level readiness multiplexing interface and would be appropriate for a future event-loop implementation. It is not imported by the current applications. |
| `queue` | Provides thread-safe queues suitable for future asynchronous outbound message dispatch. The current implementation instead uses direct sends and a lock-protected matchmaking deque. |

The standard-library approach keeps deployment simple and avoids third-party runtime dependencies. The application itself implements the finite state machine, message validation, JSON framing, score synchronization, and stateful reconnection rather than delegating those responsibilities to a networking framework.

## 7. Conclusion and limitations

TCP reliability and application-level reconnection address different failure modes: TCP retransmits missing or unacknowledged data within a connection, while the game server preserves state across separate connections. Together these mechanisms support consistent gameplay under degraded network conditions.

The packet measurements above reproduce the earlier capture analysis and were not independently reverified for this document. Wireshark's automatic analysis classifications were not independently verified, and no actual Wireshark screenshots are included. Section 4 is simulated, not evidence that the implementation was executed successfully. Alias-based reconnection is not secure authentication, and in-memory state does not survive a server restart.
