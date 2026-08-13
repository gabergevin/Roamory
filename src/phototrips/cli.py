import argparse, json
from pathlib import Path
from .sample_library import generate_sample_library
from .service import scan_library
from .scanner import MetadataExtractor
from .web import serve
from .analysis import analyze_database
from .inference import infer_missing_locations

def parser():
    root = argparse.ArgumentParser(prog="phototrips"); sub = root.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="Read-only recursive media inventory"); scan.add_argument("source", type=Path); scan.add_argument("--database", "-d", type=Path, default=Path("phototrips.db")); scan.add_argument("--exiftool", type=Path, help="Path to a workspace-local ExifTool executable")
    generate = sub.add_parser("generate-sample", help="Create a synthetic media fixture"); generate.add_argument("destination", type=Path, nargs="?", default=Path("sample_library"))
    web = sub.add_parser("serve", help="Start the read-only Phase 2 timeline/map"); web.add_argument("database", type=Path); web.add_argument("--cache", type=Path); web.add_argument("--port", type=int, default=8765)
    analyze = sub.add_parser("analyze", help="Propose read-only hierarchical trips from the latest scan"); analyze.add_argument("database", type=Path)
    infer = sub.add_parser("infer-locations", help="Infer missing GPS with explicit provenance"); infer.add_argument("database", type=Path); return root

def main(argv=None):
    import sys
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args(argv)
    if args.command == "generate-sample": print(json.dumps({"created": len(generate_sample_library(args.destination)), "destination": str(args.destination.resolve())}, indent=2)); return 0
    if args.command == "serve":
        cache = args.cache or args.database.resolve().parent / ".phototrips-cache" / "thumbnails"
        serve(args.database, cache, port=args.port); return 0
    if args.command == "analyze":
        try: print(json.dumps(analyze_database(args.database), indent=2, ensure_ascii=False)); return 0
        except (ValueError, OSError) as error: print(json.dumps({"error": str(error)}, indent=2)); return 2
    if args.command == "infer-locations":
        try: print(json.dumps(infer_missing_locations(args.database), indent=2)); return 0
        except (ValueError, OSError) as error: print(json.dumps({"error": str(error)}, indent=2)); return 2
    try: print(json.dumps(scan_library(args.source, args.database, MetadataExtractor(str(args.exiftool)) if args.exiftool else None), indent=2, ensure_ascii=False)); return 0
    except (ValueError, OSError, RuntimeError) as error: print(json.dumps({"error": str(error)}, indent=2)); return 2
