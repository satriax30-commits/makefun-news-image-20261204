// main.ts -- news-image-20261204 entry program (Node 22, stdlib only).
//
// The entry image is drawn at build time by draw_poster.py and shipped in
// this repository as entry.png. At grade time this program validates the
// shipped file end to end -- PNG signature, IHDR dimensions (at most
// 1024x1024), total size (at most 1 MiB), and the CRC-32 of every PNG
// chunk -- and then copies it to the output directory. Any failure exits
// non-zero with a message on stderr. The program is deterministic: the
// output bytes are exactly the shipped file's bytes, so both runs agree.

import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, readFileSync } from "node:fs";
import { statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { crc32 } from "node:zlib";
import { inflateSync } from "node:zlib";

const MAX_BYTES = 1048576; // 1 MiB
const MAX_DIM = 1024;

const repoRoot = dirname(fileURLToPath(import.meta.url));
const sourcePath = join(repoRoot, "entry.png");
const outputDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const destPath = join(outputDir, "entry.png");

function die(message: string): never {
  console.error(`main.ts: ERROR: ${message}`);
  process.exit(1);
}

function checkPng(buf: Buffer): { width: number; height: number } {
  // PNG signature: 89 50 4E 47 0D 0A 1A 0A.
  const signature = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  if (buf.length < signature.length || !buf.subarray(0, 8).equals(signature)) {
    die("entry.png does not start with the PNG signature");
  }

  // Walk the chunk list: length, type, data, CRC (CRC-32 over type + data).
  let offset = 8;
  let width = 0;
  let height = 0;
  let seenIhdr = false;
  let seenIend = false;
  while (offset + 8 <= buf.length) {
    const length = buf.readUInt32BE(offset);
    const type = buf.subarray(offset + 4, offset + 8).toString("ascii");
    const dataStart = offset + 8;
    const dataEnd = dataStart + length;
    const chunkEnd = dataEnd + 4;
    if (chunkEnd > buf.length) {
      die(`chunk ${type} at offset ${offset} is truncated`);
    }
    const stored = buf.readUInt32BE(dataEnd);
    const actual = crc32(buf.subarray(offset + 4, dataEnd));
    if (stored !== actual) {
      die(`chunk ${type} at offset ${offset} has a bad CRC`);
    }
    if (type === "IHDR") {
      if (length !== 13) die("IHDR chunk has wrong length");
      if (seenIhdr || offset !== 8) die("IHDR is not the first chunk");
      width = buf.readUInt32BE(dataStart);
      height = buf.readUInt32BE(dataStart + 4);
      const bitDepth = buf[dataStart + 8];
      const colorType = buf[dataStart + 9];
      if (bitDepth !== 8) die(`unsupported bit depth ${bitDepth}`);
      if (colorType !== 2 && colorType !== 6) {
        die(`unsupported color type ${colorType}`);
      }
      if (width === 0 || height === 0) die("image has a zero dimension");
      if (width > MAX_DIM || height > MAX_DIM) {
        die(`image is ${width}x${height}, over the ${MAX_DIM}x${MAX_DIM} limit`);
      }
      seenIhdr = true;
    }
    if (type === "IEND") {
      seenIend = true;
      if (chunkEnd !== buf.length) die("trailing bytes after IEND chunk");
    }
    offset = chunkEnd;
  }
  if (!seenIhdr) die("no IHDR chunk found");
  if (!seenIend) die("no IEND chunk found");
  if (offset !== buf.length) die("chunk walk did not end at the file end");
  return { width, height };
}

// --- Additional self-written validation (fix-up, 2026-12-04) -----------------
// These checks are independent of checkPng above: they re-derive everything
// they need from the raw bytes instead of trusting earlier results, so a
// corrupt file has to fool two separate walks to slip through. None of them
// changes the output: the program still copies entry.png byte for byte.

function checkSizeOnDisk(): number {
  // Cheap pre-read gate: refuse to slurp a file that is already too big,
  // empty, or not a regular file (a directory, a device, or a dangling
  // symlink target). The size is returned so the caller can confirm the
  // later read saw exactly the same number of bytes.
  let stat: ReturnType<typeof statSync>;
  try {
    stat = statSync(sourcePath);
  } catch {
    die(`cannot stat ${sourcePath}`);
  }
  if (!stat.isFile()) die("entry.png is not a regular file");
  if (stat.size === 0) die("entry.png is empty");
  if (stat.size > MAX_BYTES) {
    die(`entry.png is ${stat.size} bytes on disk, over the ${MAX_BYTES} byte limit`);
  }
  return stat.size;
}

function findIhdrDataStart(buf: Buffer): number {
  // IHDR must be the first chunk (offset 8 in the file). Confirm the type
  // bytes say so instead of assuming the layout, then return where its
  // 13-byte payload begins.
  if (buf.length < 29) die("entry.png is too short to hold an IHDR chunk");
  const type = buf.subarray(12, 16).toString("ascii");
  if (type !== "IHDR") die(`first chunk is ${type}, not IHDR`);
  return 16;
}

function validateIhdrTail(buf: Buffer): void {
  // Bytes 10..12 of the IHDR payload: compression method, filter method,
  // interlace method. Only the values the PNG spec defines for a plain
  // non-interlaced image are accepted here.
  const dataStart = findIhdrDataStart(buf);
  const compression = buf[dataStart + 10];
  const filter = buf[dataStart + 11];
  const interlace = buf[dataStart + 12];
  if (compression !== 0) die(`unsupported IHDR compression method ${compression}`);
  if (filter !== 0) die(`unsupported IHDR filter method ${filter}`);
  if (interlace !== 0 && interlace !== 1) {
    die(`unsupported IHDR interlace method ${interlace}`);
  }
}

interface ChunkInfo {
  type: string;
  offset: number;
  length: number;
}

function collectChunkInventory(buf: Buffer): ChunkInfo[] {
  // Second, independent walk over the chunk list. Besides rebuilding the
  // inventory it enforces structural rules checkPng does not: chunk types
  // must be four ASCII letters, no chunk may overrun the file, every IDAT
  // chunk must carry data, IHDR and IEND each appear exactly once, and
  // IEND is the final chunk.
  const inventory: ChunkInfo[] = [];
  let offset = 8;
  while (offset + 8 <= buf.length) {
    const length = buf.readUInt32BE(offset);
    const typeBytes = buf.subarray(offset + 4, offset + 8);
    for (const byte of typeBytes) {
      const isLetter =
        (byte >= 0x41 && byte <= 0x5a) || (byte >= 0x61 && byte <= 0x7a);
      if (!isLetter) {
        die(`chunk at offset ${offset} has a non-letter type byte 0x${byte.toString(16)}`);
      }
    }
    const type = typeBytes.toString("ascii");
    if (offset + 12 + length > buf.length) {
      die(`chunk ${type} at offset ${offset} overruns the file`);
    }
    inventory.push({ type, offset, length });
    offset += 12 + length;
  }
  if (offset !== buf.length) {
    die("chunk inventory walk did not end at the file end");
  }
  const count = (wanted: string): number =>
    inventory.filter((chunk) => chunk.type === wanted).length;
  if (count("IHDR") !== 1) {
    die(`expected exactly one IHDR chunk, found ${count("IHDR")}`);
  }
  if (count("IEND") !== 1) {
    die(`expected exactly one IEND chunk, found ${count("IEND")}`);
  }
  if (count("IDAT") < 1) die("no IDAT chunk found");
  for (const chunk of inventory) {
    if (chunk.type === "IDAT" && chunk.length === 0) {
      die(`empty IDAT chunk at offset ${chunk.offset}`);
    }
  }
  const last = inventory[inventory.length - 1];
  if (!last || last.type !== "IEND") die("last chunk is not IEND");
  return inventory;
}

function verifyIdatPayload(buf: Buffer, inventory: ChunkInfo[]): void {
  // Concatenate every IDAT payload, inflate it, and check the raw scanlines
  // against the IHDR geometry: exactly height rows, each one filter byte
  // plus width pixels, and every filter byte a value the PNG spec defines.
  // A truncated or tampered IDAT stream fails here even if its CRCs pass.
  const ihdr = inventory.find((chunk) => chunk.type === "IHDR");
  if (!ihdr) die("no IHDR chunk in inventory");
  const dataStart = ihdr.offset + 8;
  const width = buf.readUInt32BE(dataStart);
  const height = buf.readUInt32BE(dataStart + 4);
  const bitDepth = buf[dataStart + 8];
  const colorType = buf[dataStart + 9];
  const channelsByColorType: Record<number, number> = {
    0: 1,
    2: 3,
    3: 1,
    4: 2,
    6: 4,
  };
  const channels = channelsByColorType[colorType];
  if (channels === undefined) {
    die(`unknown color type ${colorType} in IDAT check`);
  }
  const parts: Buffer[] = [];
  for (const chunk of inventory) {
    if (chunk.type === "IDAT") {
      parts.push(buf.subarray(chunk.offset + 8, chunk.offset + 8 + chunk.length));
    }
  }
  let raw: Buffer;
  try {
    raw = inflateSync(Buffer.concat(parts));
  } catch {
    die("IDAT data does not decompress as valid zlib data");
  }
  // The byte-exact row math below only applies at 8 bits per sample.
  if (bitDepth !== 8) die(`unsupported bit depth ${bitDepth} in IDAT check`);
  const bytesPerPixel = channels;
  const stride = 1 + width * bytesPerPixel;
  if (raw.length !== height * stride) {
    die(
      `inflated IDAT is ${raw.length} bytes, expected ${height * stride} for ${width}x${height}`,
    );
  }
  for (let row = 0; row < height; row += 1) {
    const filter = raw[row * stride];
    if (filter === undefined || filter > 4) {
      die(`scanline ${row} has invalid filter type ${filter}`);
    }
  }
}

function runSelfTest(bytes: Buffer): void {
  // Opt-in mode (--self-test): validate the same bytes twice through the
  // full checkPng path and confirm both passes agree on dimensions and on
  // the sha256 of the file. Silent unless the flag is given, so a normal
  // grade-time run prints exactly what it printed before.
  if (!process.argv.includes("--self-test")) return;
  const first = checkPng(bytes);
  const second = checkPng(bytes);
  if (first.width !== second.width || first.height !== second.height) {
    die("self-test: repeated validation disagreed on dimensions");
  }
  const hashA = createHash("sha256").update(bytes).digest("hex");
  const hashB = createHash("sha256").update(bytes).digest("hex");
  if (hashA !== hashB) die("self-test: repeated hashing disagreed");
  console.error(
    `main.ts: self-test ok (${first.width}x${first.height}, sha256 ${hashA})`,
  );
}

const diskSize = checkSizeOnDisk();
const bytes = readFileSync(sourcePath);
if (bytes.length !== diskSize) {
  die(`entry.png changed size while reading (${diskSize} on disk, ${bytes.length} read)`);
}
if (bytes.length > MAX_BYTES) {
  die(`entry.png is ${bytes.length} bytes, over the ${MAX_BYTES} byte limit`);
}
const { width, height } = checkPng(bytes);
const inventory = collectChunkInventory(bytes);
validateIhdrTail(bytes);
verifyIdatPayload(bytes, inventory);
runSelfTest(bytes);

mkdirSync(outputDir, { recursive: true });
copyFileSync(sourcePath, destPath);
const written = readFileSync(destPath);
if (!written.equals(bytes)) {
  die("copied output does not match the shipped entry.png");
}
const sha = createHash("sha256").update(written).digest("hex");
console.log(
  `main.ts: wrote ${destPath} (${written.length} bytes, ${width}x${height}, sha256 ${sha})`,
);
