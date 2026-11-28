# ba_meta require api 9

"""
    by shailesh
    discord: shailesh_gabu_11/shailesh

    Don't able see all logs or copy specific log in bs-terminal?
    There you go this plugin helps with that by creating a new log-history window

    see below link and read doc of function to know what logs it includes:
    https://efroemling.github.io/ballistica/efro.html#efro.logging.LogHandler.get_cached

    To access this window goto plugins window and press settings of this plugin
    or type "/logs" in party window.
"""

from __future__ import annotations
from typing import override, TYPE_CHECKING

import bauiv1 as bui
from baenv import get_env_config

if TYPE_CHECKING:
    from typing import Any
    from efro.logging import LogLevel, LogHandler, LogArchive

# ba_meta export babase.Plugin
class plg(bui.Plugin):
    """ Plugin type for the GAME. """
    @override
    def has_settings_ui(self) -> bool:
        return True

    @override
    def show_settings_ui(self, source_widget: Any | None) -> None:
        if not isinstance(source_widget, bui.Widget): # for future
            source_widget = None

        plg.set_showlogs_window(widget=source_widget)

    @staticmethod
    def set_showlogs_window(widget: bui.Widget | None = None) -> None:

        main_window = bui.app.ui_v1.get_main_window()
        if main_window is None:
            menu_button = bui.get_special_widget("menu_button")
            if menu_button.selectable:
                menu_button.activate()

            bui.apptimer(0.01, lambda: plg.set_showlogs_window(widget))
            return

        if isinstance(main_window, ShowLogsWindow):
            return

        # no-op if we're not in control.
        if not main_window.main_window_has_control():
            return

        main_window.main_window_replace(
            lambda: ShowLogsWindow(origin_widget=widget)
        )

    @staticmethod
    def _get_loglvl_color(level: LogLevel) -> tuple[float, float, float]:
        from efro.logging import LogLevel

        color = (1.0, 1.0, 1.0)
        if level is LogLevel.DEBUG:
            color = (0.22, 0.74, 0.97)
        elif level is LogLevel.INFO:
            color = (0.29, 0.87, 0.50)
        elif level is LogLevel.WARNING:
            color = (0.98, 0.80, 0.08)
        elif level is LogLevel.ERROR:
            color = (0.97, 0.44, 0.44)
        elif level is LogLevel.CRITICAL:
            color = (0.88, 0.11, 0.28)

        return color


class ShowLogsWindow(bui.MainWindow):

    def __init__(
        self,
        transition: str = "in_right",
        origin_widget: bui.Widget | None = None
    ):

        assert bui.app.classic is not None
        uiscale = bui.app.ui_v1.uiscale

        # filled container in SMALL and 4:3 ration in MEDIUM and HIGH
        self.width, self.height = bui.get_virtual_screen_size()
        if uiscale is not bui.UIScale.SMALL:
            self.width = self.height * (4 / 3)
            self.height = min(self.height, self.width * (3 / 4))

        super().__init__(
            root_widget=bui.containerwidget(
                size=(self.width, self.height),
                toolbar_visibility=(
                    "menu_minimal"
                    if uiscale is bui.UIScale.SMALL
                    else "menu_full"
                ),
                scale=(
                   1.15
                   if uiscale is bui.UIScale.SMALL
                   else 0.8 if uiscale is bui.UIScale.MEDIUM
                   else 0.7
                ),
                background_art="tall",
                color=(0.2, 0.2, 0.2)
            ),
            transition=transition,
            origin_widget=origin_widget,
            refresh_on_screen_size_changes=True
        )

        # back-button
        if uiscale is bui.UIScale.SMALL:
            self._back_btn = None
            bui.containerwidget(
                edit=self._root_widget, on_cancel_call=self.main_window_back
            )
        else:
            self._back_btn = bui.buttonwidget(
                parent=self._root_widget,
                position=(60, self.height - 75),
                size=(60, 60),
                button_type="backSmall",
                label=bui.SpecialChar.BACK.value,
                autoselect=True,
                on_activate_call=self.main_window_back,
            )
            bui.containerwidget(
                edit=self._root_widget, cancel_button=self._back_btn
            )

        top_off = 45 if uiscale is bui.UIScale.SMALL else 22
        # title-text
        bui.textwidget(
            parent=self._root_widget,
            position=(self.width/2, self.height - top_off),
            size=(0, 0),
            text="Log History",
            scale=1.2,
            color=bui.app.ui_v1.title_color,
            v_align="top",
            h_align="center"
        )

        self._log_handler: LogHandler | None
        try:
            env_cfg = get_env_config()
            self._log_handler = env_cfg.log_handler
        except RuntimeError:
            self._log_handler = None

        self._scrollwidget: bui.Widget
        self._subcontainer: bui.Widget
        self._draw_body(uiscale)

    def _draw_body(self, uiscale: bui.UIScale) -> None:

        self._scrollwidth = self.width * 0.9
        self._scrollheight = self.height * 0.8

        _scroll_xpos = (self.width - self._scrollwidth) * 0.5
        self._scrollwidget = bui.scrollwidget(
        	parent=self._root_widget,
        	position=(_scroll_xpos, 50),
        	size=(self._scrollwidth, self._scrollheight),
        	highlight=False,
        	simple_culling_v=20.0,
        	selection_loops_to_parent=True,
        	claims_left_right=True,
            border_opacity=0.7,
        )

        _no_logs_text = bui.textwidget(
            parent=self._root_widget,
            position=(self.width/2, self.height/2),
            size=(0, 0),
            text="",
            color=(0.7, 0.7, 0.7, 0.7),
            v_align="center",
            h_align="center",
        )
        if self._log_handler is None:
            bui.textwidget(edit=_no_logs_text, text="No logs found")
            return

        logs = self._log_handler.get_cached()
        if len(logs.entries) == 0:
            bui.textwidget(edit=_no_logs_text, text="No logs found")
            return

        self._draw_subcon(logs, uiscale)

    def _draw_subcon(self, logs: LogArchive, uiscale: bui.UIScale) -> None:

        import textwrap

        self._subcontainer = bui.containerwidget(
            parent=self._scrollwidget, background=False
        )

        _copies_btns: list[bui.Widget] = []
        # hmmm.. rough calculations; not reliable but it's ok for now
        btn_height = 35.0
        text_margin = 22.5
        name_msg_margin = 30.0
        top_offset = 50.0 if uiscale is bui.UIScale.SMALL else 20.0

        subheight = (
            top_offset
            + name_msg_margin * len(logs.entries)
            + (btn_height + 20.0) * len(logs.entries) # 20 = btn offset
        )

        text_width = 170 if uiscale is bui.UIScale.SMALL else 100
        wraped_msgs_info: list[tuple[str, int]] = []
        for entry in logs.entries:
            wraped_msg = "\n".join(
                textwrap.fill(part, width=text_width)
                for part in entry.message.split("\n")
            )
            lines = wraped_msg.count("\n") + 1
            subheight += text_margin * lines
            wraped_msgs_info.append((wraped_msg, lines))

        bui.containerwidget(
            edit=self._subcontainer, size=(self._scrollwidth, subheight)
        )

        ypos = subheight - top_offset
        for wraped_msg_info, entry in zip(wraped_msgs_info, logs.entries):
            wraped_msg, lines = wraped_msg_info
            rowheight = (
                name_msg_margin
                + text_margin * lines
                + btn_height + 20.0
            )
            ypos -= rowheight
            rowcon = bui.containerwidget(
                parent=self._subcontainer,
                position=(0, ypos),
                size=(self._scrollwidth, rowheight),
                background=False
            )
            _row_ypos = rowheight
            bui.textwidget(
                parent=rowcon,
                position=(20, _row_ypos),
                size=(0, 0),
                text=entry.name + f" [{entry.level.name}]",
                color=(0.6, 0.6, 0.8)
            )

            _row_ypos -= name_msg_margin
            bui.textwidget(
                parent=rowcon,
                position=(20, _row_ypos),
                size=(0, 0),
                text=wraped_msg,
                scale=0.7,
                color=plg._get_loglvl_color(entry.level)
            )

            _row_ypos -= text_margin * lines + btn_height
            _copies_btns.append(
                bui.buttonwidget(
                    parent=rowcon,
                    position=(20, _row_ypos),
                    size=(100, btn_height),
                    label="Copy",
                    on_activate_call=(
                        bui.CallPartial(self._copy_msg, entry.message)
                    )
                )
            )

        # buttons navigation for pc
        if self._back_btn is not None:
            bui.widget(edit=self._back_btn, down_widget=_copies_btns[0])

        btnslen = len(_copies_btns)
        for idx in range(btnslen):
            up_widget = self._back_btn if idx == 0 else _copies_btns[idx-1]
            down_widget = None if idx == btnslen - 1 else _copies_btns[idx-1]
            bui.widget(
                edit=_copies_btns[idx],
                up_widget=up_widget, down_widget=down_widget
            )

        # scroll to the end if possible
        if hasattr(self._scrollwidget, "set_scroll_offset"): # pretty sure it's new attr
            self._scrollwidget.set_scroll_offset(subheight)

    def _copy_msg(self, msg: str) -> None:
        if bui.clipboard_is_supported():
            bui.clipboard_set_text(msg)
            bui.screenmessage("Copied to clipboard.", color=(0, 1, 0))
        else:
            bui.screenmessage("Clipboard copy is not supported!")

    @override
    def main_window_should_preserve_selection(self) -> bool:
        return False

    @override
    def get_main_window_state(self) -> bui.BasicMainWindowState:
        # Support recreating our window for back/refresh purposes.
        return bui.BasicMainWindowState(create_call=type(self))


# chat handling
def _apply_new_chat_message() -> None:
    import bascenev1

    def new_chatmessage(func):
        def wrapper(*args, **kwargs):

            msg = args[0]
            if msg.startswith("/") and msg[1:].strip() == "logs":
                plg.set_showlogs_window()
                if (party_win := bui.app.classic.party_window()) is not None:
                    party_win.close()

            return func(*args, **kwargs)
        return wrapper

    bascenev1.chatmessage = new_chatmessage(bascenev1.chatmessage)

_apply_new_chat_message()
