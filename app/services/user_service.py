from app.repositories.user_repo import UserRepo

class UserService:
    def __init__(self, repo: UserRepo):
        self.repo = repo

    def get_profile(self, user_id: int):
        user = self.repo.get_user(user_id)
        return user
