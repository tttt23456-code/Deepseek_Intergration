from alchemy_engine import SqlUtils
from sqlalchemy.orm import Session

sql_utils = SqlUtils()
query_data = {
    "table_name": "organizations_dr1",
    "column_names": [],
    "joins": [],
    "condition": {
        "category_scope": {
            "op": "LIKE",
            "value": "%技术咨询%"
        }
    }
}


query_res ,col_info= sql_utils.orm_json_select_runner(query_data)
print(query_res)
print(col_info)
# print(str(stmt))
# print(stmt)

