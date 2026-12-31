# Porting Evadney to a new platform

This guide is for contributors who bring Evadney to another operating system
or processor. The compiler, the toolchain and every `.evb` artifact are
portable: they run unchanged on any platform that has a runner. Only the
runner is native.

A new platform supplies three modules:

| Interface | Darwin arm64 module | What it provides |
| --- | --- | --- |
| [System](#the-system-interface) | `bootstrap/native/sys` | Every call to the operating system |
| [Encoder](#the-encoder-interface) | `bootstrap/native/arm64` | The processor's instructions |
| [Executable writer](#the-executable-writer-interface) | `bootstrap/native/macho` | The executable file format |

The same operating system on another processor needs only a new encoder,
apart from the [assumptions](#assumptions-outside-the-three-modules) listed
at the end. The same processor on another operating system needs the other
two.

The runner (`bootstrap/native.runner.ev`) holds the register VM, its garbage
collector, artifact loading, JSON and the host functions. It is itself an
Evadney program, in the native subset. The native backend
(`bootstrap/native.backend.ev`) turns it into an executable using the encoder
and the executable writer. You build a new platform's runner on a platform
that already has one.

## The system interface

`native.sys` is the only runner module that calls the operating system. A
test (`TestM55SYS01OnlySysCallsTheSystem`) fails when another module does, or
when this page misses a function.

Conventions:

- An address is a raw word. A number is a tagged integer.
- A *block* is memory the caller owns, in 8-byte words.
- Names and paths are C strings: bytes ending with a zero.
- A call that can fail returns a negative number, the negated error number.
  The comment on a function says when it differs.
- A signal set is a number whose bit *n* - 1 stands for signal *n*.

### Start, errors and memory

| Function | Result |
| --- | --- |
| `Start()` | Prepares the module; called once, first |
| `NotFound(result)`, `Interrupted(result)`, `NoProcess(result)`, `NoChildren(result)`, `WouldBlock(result)` | Whether a failed call failed for this reason |
| `ErrorKind(result)` | The `std.fs` status for a failed call |
| `Allocate(count)`, `Free(block)` | Zeroed memory, and its release |
| `Copy(to, from, count)`, `Move(to, from, count)`, `Fill(at, count, value)`, `Clear(at, count)` | Copy, copy between overlapping ranges, fill with a byte, fill with zeros |
| `Compare(left, right, count)`, `Equal(left, right, count)` | Byte order: negative, 0 or positive; equality |
| `Find(at, value, count)` | The address of a byte value, or Null |
| `Length(value)`, `SameString(left, right)` | C string length and equality |
| `Reserve(count)`, `Unreserve(region, count)` | Address space that takes memory when touched; its release |
| `Reclaim(at, count)` | Lets the system take back the memory behind unused pages |
| `PhysicalMemory()` | Installed memory in bytes, or 0 if unavailable (Darwin: `sysctlbyname("hw.memsize")`) |
| `AvailableMemory()` | Free (including speculative), file-backed and purgeable bytes, or -1 if unavailable |
| `PeakMemory()` | The process's peak resident memory in bytes |

The collector reserves 32 GB of address space for each heap, so `Reserve`
must not commit memory.

### Digests and randomness

| Function | Result |
| --- | --- |
| `SHA256(at, count, digest)` | A 32-byte SHA-256 digest |
| `DigestStart(state)`, `DigestAdd(state, at, count)`, `DigestFinish(state, digest)` | The same in parts, over a 128-byte block |
| `Entropy(at, count)` | At most 256 random bytes from the system |

### Process and environment

| Function | Result |
| --- | --- |
| `ParentID()` | Current parent process number |
| `Exit(status)` | Ends the process |
| `Getenv(name)`, `Setenv(name, value)`, `Environment()` | One variable; set one; all of them |
| `ExecutablePath(buffer)` | The running executable's physical path |
| `CurrentDirectory(buffer)`, `ChangeDirectory(path)` | The working directory |
| `TemporaryDirectory(buffer)` | The user's directory for temporary files |

Path buffers hold 4,096 bytes.

### Time

Clock readings below are in nanoseconds. The wait functions name their units.

| Function | Result |
| --- | --- |
| `Uptime()` | A clock that stops while the system sleeps, for timeouts |
| `Monotonic()` | A clock that includes sleep |
| `SleepMillis(ms)` | Wait against the sleep-inclusive monotonic clock. Recheck the deadline after interrupted or short waits. Accept 0 through 86,400,000 milliseconds. |
| `Precise()` | The cheapest fine clock, for measurements |
| `SleepMicros(count)` | Waits |

### Files and directories

| Function | Result |
| --- | --- |
| `Read(file, at, count)`, `Write(file, at, count)`, `Close(file)`, `Rewind(file)` | Stream operations |
| `Open(path, way, mode)`, `OpenAt(directory, path, way, mode)` | Opens a file one of ten ways; see `openFlags` |
| `SeekTo(file, offset)` | Seek an open file to an absolute 64-bit byte offset. Range reads stop at EOF or the requested byte count. |
| `LockRegularFile(path)` | Open without truncating, blocking on special files or following a final link. Create with mode 0600. Take an exclusive nonblocking lock and verify the device, inode and kind against the path. Return a close-on-exec descriptor or a negated filesystem status. Closing the descriptor releases the lock. |
| `SetMode(file, mode)` | Permission bits |
| `Stat(file, block)`, `StatPath(path, follow, block)` | Ten words: mode, size, links, device, file number, and modification and creation times |
| `Allowed(path, way)` | Whether this process may read, write or execute |
| `Rename(from, to)`, `RenameNew(from, to)`, `RenameIn(directory, from, to, replace)` | Atomic renames; `RenameNew` never replaces |
| `Remove(path)`, `RemoveIn(directory, path)` | Removes a file or an empty directory |
| `MakeDirectory(path, mode)` | A new directory |
| `MakeTemporaryDirectory(template)`, `MakeTemporaryFile(template)` | Replace the `XXXXXX` that ends the template |
| `RealPath(path, buffer)` | The physical path, without symbolic links |
| `CopyFile(from, to)` | A copy that shares storage where the system can |
| `TryLock(file)` | An exclusive advisory lock, without waiting |
| `GetAttribute(file, name, at, count)`, `SetAttribute(file, name, at, count)` | Extended attributes |
| `OpenDirectory(path)`, `NextEntry(directory)`, `CloseDirectory(directory)` | Names in a directory, in any order |

Atomic renames within a directory are required: the toolchain publishes
every output that way.

### Signals and child processes

| Function | Result |
| --- | --- |
| `BlockSignals(set)`, `UnblockSignals(set)`, `SetBlockedSignals(set)` | Change the blocked set; return the previous one |
| `PendingSignals()`, `TakeSignal(set)` | Blocked signals that arrived; removes one |
| `DefaultSignal(signal)`, `Raise(signal)` | Restores default handling; signals this process |
| `Kill(process, signal)`, `StopSignal()` | Signals a process, or its group when negative; the signal that suspends |
| `Pipe(block)` | A pipe's two ends |
| `PreparePipeWriter(file)` | Enable nonblocking writes and suppress SIGPIPE on this descriptor |
| `Spawn(arguments, environment, directory, input, output, diagnostic, blocked)` | Starts a program in a process group of its own |
| `SpawnSupervisor(arguments, environment, input, output, locks)`, `DetachOwner()` | Close the listed lock descriptors and start a fresh session with default signals and a closed descriptor table, then orphan its owner and reap the intermediate child |
| `ForkJob(args, env, directory, output, diagnostic, gate)`, `ReleaseJob(gate, run)` | Start a group leader, then authorize exec after its identity is durable. Owner death before release closes the gate |
| `StatIn(directory, name, block)` | Inspect a directory entry without following its final symlink or opening a descriptor |
| `JobLock(fd, set)` | Set an exclusive POSIX record lock or query its owner without acquiring it |
| `ChildEnded(pid)`, `WaitJobChild(pid, result)` | Observe an unreaped child using waitid with WNOWAIT; reap with a bounded nonblocking wait |
| `GroupOf(pid)`, `ZombieStatus(pid, birth)`, `JobExitEvent(queue, pid)` | Current group and wait status from a matching zombie or a registered exit event |
| `JobPipeIO(fd, data, size, writing)` | Bounded transfer on a private nonblocking handshake pipe |
| `ProcessBirth(pid, zombie)`, `GroupHasChildren(pid)` | Read a process's Unix birth time in microseconds, optionally including zombies, and look for surviving group members |
| `JobDiskRoom(fd)`, `Flush(fd)` | Query available blocks on the job volume and flush a file before publishing it |
| `UnixMS()`, `SupervisorPID()` | Wall-clock milliseconds and the caller's process number |
| `SuppressPipeSignal(fd)` | Report a closed reader through the write result while preserving blocking writes |
| `EventQueue()`, `WatchJob(queue, id, filter, notes)`, `WaitJobEvent(queue, ms)` | Watch the job's directory, output, process exit and volume events; wait until an event or the next deadline |
| `FileSocketPair(ends)`, `FileReply(file, sending, passing, value)` | A private socket pair between the runner and a helper process; sends or receives one signed word. With `passing`, a value of 0 or more is an open descriptor, which arrives close-on-exec |
| `IsolateWorker(reader, sender)`, `ExitChild()` | Puts a forked worker in its own process group and closes every descriptor above 2 except its two pipes; ends a forked child at once, without exit handlers |
| `Wait(process, block, result)` | A child's end: exit status, signal and peak memory |
| `Children(process, block, capacity)` | A process's children |
| `SetPoll(list, slot, file)`, `SetPollOutput(list, slot, file)`, `PollFile(list, slot)`, `PollReady(list, slot)`, `Poll(list, count, milliseconds)` | Waits for several streams |

### Network

| Function | Result |
| --- | --- |
| `Listen(host, port)`, `Accept(file)` | A non-blocking listening TCP socket and non-blocking clients |
| `Receive(file, at, count)`, `Send(file, at, count)`, `ShutdownWrite(file)` | Reads and writes a client; ends only the sending side |

### Dynamic libraries

`std.ffi` and SQLite use these.

| Function | Result |
| --- | --- |
| `Library(path)`, `LoadedLibrary(path)`, `CloseLibrary(library)` | Loads a library; finds one already loaded; releases it |
| `Symbol(library, name)` | A function's address, or Null |
| `Invoke(address, count, a, b, c, d, e)`, `InvokeNumber(address, count, a, b, c, d, e)` | Calls a C function; the second returns its `int` |

## The encoder interface

`native.arm64` has one function for each instruction form. Each takes
register numbers and immediate values and returns the 32-bit instruction
word, or -1 when an operand does not fit the form. The backend then refuses
the program.

- **Arithmetic and logic:** `AddRegister`, `AddScaled4`, `AddScaled8`,
  `AddHalved`, `AddImmediate`, `AddImmediatePages`, `SubRegister`,
  `SubImmediate`, `SubImmediatePages`, `Mul`, `SignedDiv`, `And`, `Or`,
  `OrOne`, `Xor`, `ShiftLeft`, `ShiftLeftBy`, `ShiftRightSigned`,
  `ShiftRightBy`
- **Checked arithmetic:** `AddSet`, `AddSetImmediate`, `SubSet` and
  `SubSetImmediate` also set the flags; `MulHigh` gives the high half of a
  product; `MulSub`. The backend branches on `Vs` or `Ne` to stop on overflow
- **Bit fields:** `ExtractBits`, `ExtractSignedBits`, `InsertBits`
- **Moves and constants:** `Move`, `MoveLow`, `MoveHigh`, `MoveNot`,
  `MoveKeep`, `AddressPage`, `AddressHere`
- **Comparison:** `Compare`, `CompareImmediate`, `CompareImmediate32`,
  `CompareShifted`, `SetCondition`, and the conditions `Eq`, `Ne`, `Ge`, `Lt`,
  `Gt`, `Le`, `Hi`, `Vs`
- **Loads:** `Load64`, `LoadUnscaled64`, `LoadIndexed64`,
  `LoadIndexedSigned32`, `LoadSignedWord`, `LoadHalfword`, `LoadByte`
- **Stores:** `Store64`, `Store64Offset`, `StoreUnscaled64`, `StoreWord32`,
  `StoreHalfword`, `StoreByte`, `PushPair`, `PopPair`
- **Control flow:** `Branch`, `ConditionalBranch`, `CallRegister`,
  `BranchRegister`, `Return`

`native.listing` renders the encoded words as assembly text for
`EV_NATIVE_LISTING`. It is a debugging aid; a port can add it later.

## The executable-writer interface

`native.macho` has two functions:

| Function | Result |
| --- | --- |
| `Layout()` | A `LayoutInfo`: page size, the offsets of code, data and native globals in the file, and the address the image loads at |
| `Build(layout, code, data)` | The bytes of a complete executable |

`Build` receives finished code: the backend has resolved every branch and
data address from `Layout`. The image must import four C functions, in this
order, as the first four words of its data: `write`, `strcmp`, `dlopen` and
`dlsym`. `native.sys` finds every other function by name through `dlsym`. On
Darwin, `Build` also signs the image, because arm64 macOS runs no unsigned
code.

## Assumptions outside the three modules

- The backend assigns AArch64 registers itself: arguments, results and
  short-lived values use `x0`-`x15`, call targets and intermediate results
  `x16` and `x17`, the runner's state `x19`-`x21`, and a function's most used
  values `x22`-`x28`. A processor with fewer registers needs changes in
  `bootstrap/native.backend.ev`.
- C calls pass at most six integer or pointer arguments in registers, and
  never variable arguments. Darwin `native.sys` calls the fixed-arity
  `__fcntl(int, int, long)` kernel wrapper when it needs descriptor flags.
- Memory is little-endian and pages are at most 64 KB.
- `std.ffi` checks a library's Mach-O header before it loads it
  (`cInspectImage` in the runner). Another executable format needs its own
  check.
- The runner loads SQLite from `/usr/lib/libsqlite3.dylib`, and
  `ev verify release` reads free memory from `/usr/bin/memory_pressure`.

## Bringing up a port

1. Write the three modules, and add their paths to
   `toolchain/active-sources.txt`.
2. On a platform with a runner, build the backend and the runner, then lower
   the runner:

   ```sh
   ev build -o backend.evb bootstrap/native.backend.ev
   ev build -o runner.evb bootstrap/native.runner.ev
   ev run backend.evb -- build -o ev runner.evb
   ```

3. Copy `ev` to the new platform, next to `compiler.evb` and
   `toolchain.evb`. `ev --native-self-test` exits with status 42, and
   `ev --native-test-supervisor` with 0.
4. Run the suites:

   ```sh
   ev test --fixtures testdata test/toolchain
   ev test --fixtures . testdata/m17/release
   ```

   They cover the VM, JSON, paths, processes and packages, and expect the
   same results on every platform.
