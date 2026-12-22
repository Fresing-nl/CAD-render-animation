"""Study 0793: Unreal runs this at every start of the test project. When the kit asks for it, it starts the reading,
the measuring or the live link; opened by hand it does nothing."""
import os

if os.environ.get("FR0793_MODE") in ("import", "measure", "live"):
    import fr_play
    fr_play.start()
