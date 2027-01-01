import os
import sys


def _packaged_smoke_test():
    """Explicit offline, isolated build self-check; never reads the player's saves."""
    import tempfile
    import traceback
    from pathlib import Path
    log_path = os.environ.get("DD_SMOKE_LOG")
    def emit(message):
        if log_path:
            Path(log_path).write_text(message + "\n", encoding="utf-8")
    try:
        with tempfile.TemporaryDirectory(prefix="dd-packaged-smoke-") as directory:
            os.environ["DD_PREVIEW_DATA_DIR"] = directory
            os.environ["DD_PREVIEW_OFFLINE"] = "1"
            os.environ["DD_NO_BGM"] = "1"
            os.environ["SDL_VIDEODRIVER"] = "dummy"
            os.environ["SDL_AUDIODRIVER"] = "dummy"
            import pygame
            from core.game import Game
            from core import prologue, save_load
            from core.constants import VERSION
            pygame.init()
            try:
                game = Game()
                game._render()
                game._new_game(play_prologue=True, char_name="BuildSmoke")
                assert game._prologue and game.player.level == 99
                game._render()
                assert game._prologue.warmup and not game.dungeon.enemies
                prologue.begin_waves(game)
                assert not game._prologue.warmup
                game._process({"type": "attack"})
                assert game._prologue.kills >= 1
                assert not save_load.has_save(1)
                # Exercise the production transition, render, save and resume.
                prologue.loss(game, skipped=True)
                prologue.tick(game, 1500)
                game._render()
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode=""))
                game._handle_events(16)
                assert game._prologue is None and game.player.level == 1
                assert save_load.has_save(1)
                game._continue_game(1)
                assert game.player.level == 1 and game.player.char_name == "BuildSmoke"
                assert game.player.memory_journey
                game._render()
                emit(f"PASS Dungeon Door {VERSION}: packaged real game startup, prologue render/attack, loss, clean save/reload.")
                return 0
            finally:
                pygame.quit()
    except Exception:
        emit(traceback.format_exc())
        return 1


def main():
    # CI-only self-check is explicit and has its own offline temp profile.
    if "--smoke-test" in sys.argv[1:]:
        sys.exit(_packaged_smoke_test())
    try:
        import pygame
    except ImportError:
        print("pygame-ce를 먼저 설치해주세요:")
        print("  pip install pygame-ce")
        sys.exit(1)
    from core.game import Game

    pygame.init()

    # 테스트 모드: python3 main.py -test [층수]
    test_floor = None
    args = sys.argv[1:]
    if '-test' in args:
        idx = args.index('-test')
        test_floor = 1
        if idx + 1 < len(args):
            try:
                test_floor = int(args[idx + 1])
            except ValueError:
                pass

    game = Game()
    if test_floor is not None:
        game._test_floor = test_floor
    game.run()
    pygame.quit()
    sys.exit()


if __name__ == '__main__':
    main()
