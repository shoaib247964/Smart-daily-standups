from supabase import create_client


class SupabaseStandupStore:
    def __init__(self, url, key, table_name):
        self.table_name = table_name
        self.client = create_client(url, key)

    def save_standup(self, raw_update, formatted_update):
        record = {
            "raw_update": raw_update,
            "did": formatted_update["did"],
            "will_do": formatted_update["will_do"],
            "blockers": formatted_update["blockers"],
            "summary": formatted_update["summary"],
        }
        response = self.client.table(self.table_name).insert(record).execute()
        print("[Store] Standup item saved to Supabase")
        return response.data[0]

    def list_standups(self):
        response = (
            self.client.table(self.table_name)
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )
        return response.data
