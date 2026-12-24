# Data Dictionary - analysis_ready.csv

Unit of analysis: سهم / يوم تداول | Rows: 43,676 | Period: 2016-01-03 to 2026-12-18

| Column | Type | Description |
|---|---|---|
| Date | datetime64[ns] | تاريخ يوم التداول |
| Ticker | object | رمز السهم (.CA = البورصة المصرية) |
| Company | object | اسم الشركة |
| Country | object | Egypt أو USA |
| Sector | object | القطاع (بيستخدم لمقارنة السهم المصري بنظيره الأمريكي) |
| Currency | object | عملة السعر الأصلي: EGP أو USD |
| Open | float64 | سعر الافتتاح بالعملة المحلية |
| High | float64 | أعلى سعر في اليوم |
| Low | float64 | أقل سعر في اليوم |
| Close | float64 | سعر الإغلاق (غير معدّل) |
| Adj Close | float64 | سعر الإغلاق المعدّل بالتوزيعات والتجزئة، ده المستخدم في العوائد |
| Volume | float64 | حجم التداول (عدد الأسهم) |
| Dividends | float64 | توزيعات الأرباح في اليوم لو وُجدت |
| Stock Splits | float64 | نسبة تجزئة السهم لو حصلت |
| USD_EGP | float64 | سعر الدولار بالجنيه (آخر سعر متاح خلال 5 أيام) |
| Close_USD | float64 | سعر الإغلاق بالدولار |
| Adj_Close_USD | float64 | سعر الإغلاق المعدّل بالدولار |
| Daily_Return | float64 | العائد اليومي بالعملة المحلية = تغيّر Adj Close عن اليوم السابق |
| Daily_Return_USD | float64 | العائد اليومي بالدولار (المقارنة العادلة بين مصر وأمريكا) |
| Index_Return | float64 | عائد المؤشر في نفس اليوم: EGX30 للمصري وS&P 500 للأمريكي |
| Excess_Return | float64 | عائد السهم المحلي ناقص عائد مؤشر سوقه |
| Volatility_30d | float64 | التذبذب على 30 يوم بالدولار (annualized) |
| Cumulative_Return_USD | float64 | قيمة 100 دولار استثمرتها في أول يوم بالسهم |
| Drawdown_USD | float64 | النزول عن أعلى قمة وصلها السهم بالدولار (سالب) |
| Return_Outlier | bool | True لو العائد اليومي أكبر من 20% (معلّم ومش محذوف) |
| Zero_Volume | bool | True لو مفيش تداول في اليوم |
| Year | int32 | السنة |
| Quarter | int32 | الربع |
| Month | int32 | الشهر |
| Weekday | object | اسم اليوم |
| Period | category | الفترة الاقتصادية: قبل/بعد التعويم، كورونا، التخفيضات |
