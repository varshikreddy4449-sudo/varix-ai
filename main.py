"""
VARIX Entry Point - Voice-First Personal Assistant
Run: python main.py
"""

from varix_core import VarixCore

def main():
    """Main entry point for VARIX"""
    varix = None
    try:
        varix = VarixCore()
        varix.run()
    except KeyboardInterrupt:
        print("\n\nVARIX shutdown complete.")
        if varix:
            varix.cleanup()
    except Exception as e:
        print(f"\nFatal error: {e}")
        if varix:
            varix.cleanup()
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

