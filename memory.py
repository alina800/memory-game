from datetime import datetime
import random
import sqlite3
import sys
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


def init_db():
  """Инициализация базы данных SQLite3 для сохранения результатов"""
  conn = sqlite3.connect("memory_game.db")
  cursor = conn.cursor()
  cursor.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            difficulty TEXT,
            moves INTEGER,
            time_seconds INTEGER,
            date TEXT
        )
    """)
  conn.commit()
  conn.close()


class StatsDialog(QDialog):
  """Окно для отображения статистики прошлых игр"""

  def __init__(self, parent=None):
    super().__init__(parent)
    self.setWindowTitle("Статистика игр")
    self.resize(450, 300)
    self.initUI()

  def initUI(self):
    layout = QVBoxLayout(self)
    layout.setContentsMargins(10, 10, 10, 10)

    # Таблица результатов
    self.table = QTableWidget()
    self.table.setColumnCount(4)
    self.table.setHorizontalHeaderLabels(
        ["Уровень", "Ходы", "Время (сек)", "Дата"]
    )
    self.table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )
    layout.addWidget(self.table)

    # Кнопка закрытия
    close_btn = QPushButton("Закрыть")
    close_btn.clicked.connect(self.accept)
    layout.addWidget(close_btn)

    self.load_data()

  def load_data(self):
    conn = sqlite3.connect("memory_game.db")
    cursor = conn.cursor()
    cursor.execute("""
            SELECT difficulty, moves, time_seconds, date 
            FROM scores 
            ORDER BY id DESC
        """)
    rows = cursor.fetchall()
    conn.close()

    self.table.setRowCount(len(rows))
    for row_idx, row_data in enumerate(rows):
      for col_idx, value in enumerate(row_data):
        item = QTableWidgetItem(str(value))
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.setItem(row_idx, col_idx, item)


class MemoryGameApp(QMainWindow):

  def __init__(self):
    super().__init__()
    init_db()
    self.initUI()

  def initUI(self):
    self.setWindowTitle("Игра Память")

    central_widget = QWidget()
    self.setCentralWidget(central_widget)

    # Главный макет с минимальными отступами
    main_layout = QVBoxLayout(central_widget)
    main_layout.setContentsMargins(10, 10, 10, 10)
    main_layout.setSpacing(5)

    # --- Верхняя панель управления ---
    control_layout = QHBoxLayout()
    control_layout.setContentsMargins(0, 0, 0, 0)
    control_layout.setSpacing(5)

    self.difficulty_combo = QComboBox()
    self.difficulty_combo.addItem("Лёгкий (3x3)", (3, 3, 4))
    self.difficulty_combo.addItem("Средний (4x4)", (4, 4, 8))
    self.difficulty_combo.addItem("Сложный (5x5)", (5, 5, 12))

    control_layout.addWidget(QLabel("Уровень:"))
    control_layout.addWidget(self.difficulty_combo)

    self.start_btn = QPushButton("Начать игру")
    self.start_btn.clicked.connect(self.start_game)
    control_layout.addWidget(self.start_btn)

    # Кнопка «Статистика»
    self.stats_btn = QPushButton("Статистика")
    self.stats_btn.clicked.connect(self.show_stats)
    control_layout.addWidget(self.stats_btn)

    main_layout.addLayout(control_layout)

    # --- Панель статистики текущей игры (ходы и время) ---
    stats_layout = QHBoxLayout()
    stats_layout.setContentsMargins(0, 0, 0, 0)
    stats_layout.setSpacing(0)

    self.moves_label = QLabel("Ходы: 0")
    self.time_label = QLabel("Время: 0с")
    stats_layout.addWidget(self.moves_label)
    stats_layout.addStretch()
    stats_layout.addWidget(self.time_label)

    main_layout.addLayout(stats_layout)

    # --- Игровое поле (сетка карточек) ---
    self.grid_layout = QGridLayout()
    self.grid_layout.setContentsMargins(0, 0, 0, 0)
    self.grid_layout.setHorizontalSpacing(5)
    self.grid_layout.setVerticalSpacing(5)
    main_layout.addLayout(self.grid_layout)

    # --- Таймер игрового времени ---
    self.game_timer = QTimer(self)
    self.game_timer.timeout.connect(self.update_time)
    self.elapsed_time = 0

    # Состояние игры
    self.moves = 0
    self.pairs_found = 0
    self.total_pairs = 0
    self.first_card = None
    self.second_card = None
    self.can_click = True
    self.buttons = []

    self.adjustSize()

  def show_stats(self):
    """Открытие диалогового окна со статистикой"""
    dialog = StatsDialog(self)
    dialog.exec()

  def start_game(self):
    while self.grid_layout.count():
      item = self.grid_layout.takeAt(0)
      widget = item.widget()
      if widget:
        widget.deleteLater()

    self.buttons = []
    self.moves = 0
    self.pairs_found = 0
    self.elapsed_time = 0
    self.moves_label.setText("Ходы: 0")
    self.time_label.setText("Время: 0с")

    rows, cols, self.total_pairs = self.difficulty_combo.currentData()

    all_emojis = [
        "🍎",
        "🍌",
        "🍇",
        "🍉",
        "🍓",
        "🍒",
        "🍍",
        "🥝",
        "🥑",
        "🥥",
        "🍋",
        "🍊",
        "🍐",
        "🍑",
        "🍈",
        "🍅",
    ]
    selected_emojis = random.sample(all_emojis, self.total_pairs)
    card_values = selected_emojis * 2

    total_cells = rows * cols
    if len(card_values) < total_cells:
      card_values.append(None)

    random.shuffle(card_values)

    idx = 0
    for r in range(rows):
      for c in range(cols):
        val = card_values[idx]
        btn = QPushButton()
        btn.setFixedSize(65, 65)
        btn.setStyleSheet("font-size: 24px;")

        if val is None:
          btn.setText("⭐")
          btn.setEnabled(False)
        else:
          btn.setProperty("hidden_value", val)
          btn.setText("❓")
          btn.clicked.connect(lambda checked, b=btn: self.card_clicked(b))

        self.grid_layout.addWidget(btn, r, c)
        self.buttons.append(btn)
        idx += 1

    self.game_timer.start(1000)
    self.can_click = True
    self.first_card = None
    self.second_card = None

    self.adjustSize()

  def card_clicked(self, btn):
    if not self.can_click:
      return
    if btn == self.first_card or btn.property("matched"):
      return

    val = btn.property("hidden_value")
    btn.setText(val)

    if not self.first_card:
      self.first_card = btn
    else:
      self.second_card = btn
      self.can_click = False
      self.moves += 1
      self.moves_label.setText(f"Ходы: {self.moves}")

      val1 = self.first_card.property("hidden_value")
      val2 = self.second_card.property("hidden_value")

      if val1 == val2:
        self.first_card.setProperty("matched", True)
        self.second_card.setProperty("matched", True)
        self.first_card.setEnabled(False)
        self.second_card.setEnabled(False)
        self.pairs_found += 1
        self.first_card = None
        self.second_card = None
        self.can_click = True

        if self.pairs_found == self.total_pairs:
          self.game_timer.stop()
          self.save_score()
          QMessageBox.information(
              self,
              "Победа! 🎉",
              f"Вы нашли все пары!\nКоличество ходов: {self.moves}\nВремя игры:"
              f" {self.elapsed_time} сек.",
          )
      else:
        QTimer.singleShot(1000, self.hide_mismatched)

  def hide_mismatched(self):
    if self.first_card:
      self.first_card.setText("❓")
    if self.second_card:
      self.second_card.setText("❓")
    self.first_card = None
    self.second_card = None
    self.can_click = True

  def update_time(self):
    self.elapsed_time += 1
    self.time_label.setText(f"Время: {self.elapsed_time}с")

  def save_score(self):
    diff_text = self.difficulty_combo.currentText()
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect("memory_game.db")
    cursor = conn.cursor()
    cursor.execute(
        """
            INSERT INTO scores (difficulty, moves, time_seconds, date)
            VALUES (?, ?, ?, ?)
        """,
        (diff_text, self.moves, self.elapsed_time, date_str),
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
  app = QApplication(sys.argv)
  window = MemoryGameApp()
  window.show()
  sys.exit(app.exec())