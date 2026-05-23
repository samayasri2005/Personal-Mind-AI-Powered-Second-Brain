import os
from dotenv import load_dotenv

load_dotenv(".env")
from composio import ComposioToolSet, Action
t = ComposioToolSet(api_key=os.environ.get('COMPOSIO_API_KEY'))
res = t.execute_action(Action.TODOIST_GET_ALL_TASKS, {})

with open('todoist_res.txt', 'w') as f:
    f.write(str(type(res)) + '\n' + str(res))
