from pydantic import BaseModel


class GenerateQuizRequest(BaseModel):
    num_questions: int = 10


class AnswerRequest(BaseModel):
    question_id: str
    user_answer: str
    correct_answer: str


class QuizResult(BaseModel):
    quiz_id: str
    score: int
    total: int
    percentage: int
