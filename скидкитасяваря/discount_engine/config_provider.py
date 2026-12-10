class ConfigProvider:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.configs = []
        return cls._instance

    def set_configs(self, configs):
        self.configs = configs

    def get_configs(self):
        return self.configs