"""
Configuração da conexão com o banco SQLite.
"""

# from sqlalchemy import Engine, create_engine
# from sqlalchemy.orm import sessionmaker

# DATABASE_URL = "sqlite:///./bookmarks.db"

# engine: Engine = create_engine(
#     url=DATABASE_URL,
#     connect_args={"check_same_thread": False},
# )

# session_local = sessionmaker(
#     autocommit=False,
#     autoflush=False,
#     bind=engine,
# )
