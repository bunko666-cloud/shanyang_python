# 台灣長鬃山羊 Python 版（shanyang-python）

台灣長鬃山羊（`shanyang`）同一組 16 支函式的 Python 語言版本。

它不取代 PostgreSQL 擴充 [shanyang](https://github.com/bunko666-cloud/shanyang)，也不取代純 SQL 可攜版 [shanyang_portable](https://github.com/bunko666-cloud/shanyang_portable)。這個版本給沒有 PostgreSQL 的 Python 程式直接 `import`，不連資料庫，也不呼叫擴充。

只用 Python 標準庫，不需要 PostGIS、PROJ 或 GDAL。

## 安裝

在本目錄執行：

```bash
python3 -m pip install .
```

安裝後：

```python
import shanyang
```

套件名稱是 `shanyang-python`，匯入名稱是 `shanyang`。

## 使用範例

```python
import shanyang

print(shanyang.shanyang_normalize_tw_address("台北市忠孝東路4段216巷27弄1號3樓之2"))
# 臺北市忠孝東路四段216巷27弄1號3樓之2

print(shanyang.shanyang_tw_address_key("106台北市大安區復興南路一段390號2樓之1"))
# 臺北市|大安區|復興南路|1||||390||2|1|

print(shanyang.shanyang_wgs84_to_twd97(25.033964, 121.564468))
# {'x': 306962.3199, 'y': 2769658.2227}

print(shanyang.shanyang_geohash_encode(25.033964, 121.564468, 7))
# wsqqqm2
```

## 公開函式

函式名稱與 PostgreSQL 版相同。任一必要參數是 `None` 時回傳 `None`，對應 SQL 函式的 `STRICT`。參數不合法時丟出 `shanyang.ParamError`，它是 `ValueError` 的子類別。

### 門牌

| 函式 | 說明 |
|---|---|
| `shanyang_tw_cn_to_int(val)` | 中文數字、全形數字、地下樓層轉整數。`三百零五` → `305`，`廿一` → `21`，`B1` → `-1` |
| `shanyang_tw_int_to_cn(val)` | 整數轉中文數字，範圍 `-99` 到 `99999`。`21` → `二十一`，`-1` → `地下一` |
| `shanyang_tw_city_normalize(val)` | 縣市正規化。`台北市` → `臺北市`，`台北縣板橋市` → `新北市板橋區` |
| `shanyang_parse_tw_address(addr)` | 拆成字典，鍵為 `zip`、`city`、`district`、`village`、`neighborhood`、`road`、`section`、`lane`、`alley`、`sub_alley`、`number`、`sub_number`、`floor`、`sub_floor`、`room`、`rest` |
| `shanyang_normalize_tw_address(addr)` | 門牌標準化字串 |
| `shanyang_tw_address_key(addr)` | 跨表比對用的門牌鍵 |

### 座標

| 函式 | 說明 |
|---|---|
| `shanyang_twd97_to_wgs84(x, y, zone=121)` | TWD97 轉 WGS84，回傳 `lat`、`lon`，9 位小數。`zone` 只能是 `121` 或 `119` |
| `shanyang_wgs84_to_twd97(lat, lon, zone=121)` | WGS84 轉 TWD97，回傳 `x`、`y`，4 位小數。台北 101 為 `x=306962.3199`、`y=2769658.2227` |
| `shanyang_tw_in_bounds(lat, lon)` | 經緯度是否在台灣本島與澎金馬、蘭嶼、綠島的合理範圍 |
| `shanyang_dms_to_dd(dms)` | 度分秒轉十進位度。`25°02'02.3"N` → `25.0339722222` |

### 輕量空間

| 函式 | 說明 |
|---|---|
| `shanyang_haversine_m(lat1, lon1, lat2, lon2)` | 球面距離，單位公尺 |
| `shanyang_bearing_deg(lat1, lon1, lat2, lon2)` | 初始方位角，正北為 0 度 |
| `shanyang_bbox_deg(lat, lon, radius_m)` | 指定半徑的經緯度外接矩形，鍵為 `min_lat`、`max_lat`、`min_lon`、`max_lon` |
| `shanyang_point_in_polygon(lat, lon, polygon)` | 點是否在多邊形內。`polygon` 是 `[lat, lon]` 組成的陣列 |
| `shanyang_geohash_encode(lat, lon, precision=7)` | Geohash 編碼，精度 1 到 12 |
| `shanyang_geohash_decode(hash)` | Geohash 解碼，回傳中心點與邊界 |

## 測試

```bash
python3 -m unittest discover -s tests -v
```

## 授權

Apache License 2.0。
