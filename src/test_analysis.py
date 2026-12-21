"""使用 assert 驗證資料解析、CSV 寫入與平均值計算。"""

from pathlib import Path
from tempfile import TemporaryDirectory
from storage import parse_payload, append_csv, read_csv, calculate_average


def run_tests():
    """使用暫存檔測試，不修改正式感測資料。"""
    valid = parse_payload('{"temp":24,"hum":60}')
    assert valid == {"temp": 24.0, "hum": 60.0}
    assert parse_payload('{"temp":null,"hum":50}') is None
    assert parse_payload('{"temp":25,"hum":101}') is None
    assert parse_payload('{"temp":25,"hum":true}') is None
    assert parse_payload('{"temp":1e999,"hum":50}') is None
    assert parse_payload('invalid json') is None
    assert calculate_average([]) is None

    with TemporaryDirectory() as directory:
        file_path = Path(directory) / "readings.csv"
        assert read_csv(file_path) == []
        append_csv(file_path, valid)
        append_csv(file_path, {"temp": 26, "hum": 80})
        records = read_csv(file_path)
        assert calculate_average(records) == {
            "count": 2,
            "avg_temp": 25.0,
            "avg_hum": 70.0
        }

        lines = file_path.read_text(encoding="utf-8").splitlines()
        assert lines[0] == "timestamp,temperature,humidity"
        assert len(lines) == 3
        # 損壞列不影響其他有效資料的統計。
        with file_path.open("a", encoding="utf-8") as file:
            file.write("bad,not-a-number,50\n")
        assert len(read_csv(file_path)) == 2

    print("所有資料解析、CSV 寫入及歷史統計測試通過。")


if __name__ == "__main__":
    run_tests()
