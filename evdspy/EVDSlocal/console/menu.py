"""Interactive console menu powered by Rich."""

from dataclasses import dataclass, field
from typing import Callable, List, Sequence, Union

from ..common.colors import (
    print_with_failure_style,
    print_with_info_style,
)
from ..config.config import config

do_nothing: Callable[[], bool] = lambda: True


@dataclass
class MenuItem:
    """Single entry displayed in MenuMaker."""

    func: Union[Callable, str]
    disp: str
    description: str = ""
    sleeptime: int = 0
    clear: bool = False
    name: str = ""
    callable_func: Callable = do_nothing

    def __post_init__(self):
        if callable(self.func):
            self.name = self.func.__name__
            self.callable_func = self.func
        elif isinstance(self.func, str):
            self.name = self.func
        else:
            self.name = self.disp


@dataclass
class MenuMaker:
    menu_items: Sequence[MenuItem] = field(default_factory=list)
    message: str = "\nSelection (number, or 'q' to exit): "
    exit_item: bool = True
    exit_: bool = False
    exit_menu_call_back: Callable = do_nothing

    def __post_init__(self):
        self.menu_items = list(self.menu_items)
        if self.exit_item:
            self.menu_items.append(
                MenuItem(self.exit, "Exit", description="Quit the menu")
            )

    def exit(self):
        self.exit_ = True
        self.exit_menu_call_back()
        return -1

    def make_table(self, items: Sequence[MenuItem]):
        from rich.console import Console
        from rich.table import Table

        table = Table(title=f"evdspy {config.version} — Interactive Menu")
        table.add_column("#", justify="right", style="cyan", no_wrap=True)
        table.add_column("Action", style="green")
        table.add_column("Description", style="magenta")
        for index, item in enumerate(items, start=1):
            style = "red" if item.func == self.exit else None
            table.add_row(str(index), str(item.disp), str(item.description), style=style)
        Console().print(table)

    def menu_exists_and_callable(self, choice: str):
        choice = str(choice).strip()
        if choice.isdigit():
            idx = int(choice)
            if 1 <= idx <= len(self.menu_items):
                menu_item = self.menu_items[idx - 1]
                return callable(menu_item.func), menu_item.callable_func, menu_item
        return False, False, False

    def display(self):
        while not self.exit_:
            self.make_table(self.menu_items)
            if config.current_mode_is_test:
                return
            try:
                ans = input(self.message).strip()
            except (KeyboardInterrupt, EOFError):
                print()
                self.exit()
                return

            if ans.lower() in ("q", "quit", "e", "exit"):
                self.exit()
                return

            cond, func, _ = self.menu_exists_and_callable(ans)
            if not cond:
                print_with_info_style(
                    f"Please enter a number between 1 and {len(self.menu_items)} (or 'q' to exit)."
                )
                continue

            try:
                result = func()
                if result == -1:
                    self.exit_ = True
            except (KeyboardInterrupt, EOFError):
                print()
            except Exception as exc:
                print_with_failure_style(f"Error: {exc}")


__all__ = [
    "MenuItem",
    "MenuMaker",
]
