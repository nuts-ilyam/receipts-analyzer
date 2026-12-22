import logging

from openai.types.chat import ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam, ChatCompletion

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.crud import get_product_id_by_alias
from llm.constants import DUPL_FILTER_THRESHOLD, DUPL_LIMIT, MODEL_TEMPERATURE, LLM_CONFIDENCE_THRESHOLD
from llm.prompts import user_prompt, system_prompt
from llm.schemas import response_format, CandidateMatch
from db.models import Product
from openai import OpenAI
from db.session import settings
from core.logging import time_logging

logger = logging.getLogger(__name__)

def get_llm_candidates(session:Session,
                       search_product_name: str) -> dict[int, str] | None:

        score_col = func.similarity(Product.name, search_product_name).label("score")

        stmt = (
            select(Product.id,
                   Product.name,
                   score_col
                   )
            .where(score_col > DUPL_FILTER_THRESHOLD)
            .order_by(score_col.desc())
            .limit(DUPL_LIMIT)
        )
        # if empty
        result = session.execute(stmt).all()
        if result:
            candidates_dict = {x[0]: x[1] for x in result}
            return candidates_dict
        else:
            return None


def prepare_user_prompt(product_name: str, candidates: dict[int, str]) -> str:
    return user_prompt.format(
        product_name=product_name,
        candidates="\n".join(f"ID={k} : {v}" for k, v in candidates.items())
    )


@time_logging("Requesting LLM")
def request_llm(product_name: str, candidates: dict[int, str]) -> ChatCompletion:
    logger.debug(f"Requesting the model {settings.llm.llm_model_name} at {settings.llm.llm_base_url} for "
                 f"product={product_name}.")
    client = OpenAI(
        base_url=settings.llm.llm_base_url,
        api_key=settings.llm.llm_api_key,
    )
    try:
        response = client.chat.completions.create(
            model=settings.llm.llm_model_name[0],
            response_format=response_format,
            messages=[
                ChatCompletionSystemMessageParam(role="system", content=system_prompt),
                ChatCompletionUserMessageParam(role="user",
                                               content=prepare_user_prompt(
                                                   product_name=product_name,
                                                   candidates=candidates
                                               )),
            ],
            temperature=MODEL_TEMPERATURE,
            extra_body={
                "models": settings.llm.llm_model_name[1:],
            }
        )

    except Exception as e:
        logger.exception(f"Exception while requesting LLM: {e}")
        raise

    return response


def get_matched_product_id(session:Session, product_name: str) -> int | None:
    product_id = get_product_id_by_alias(session, alias=product_name)

    if product_id:
        return product_id

    llm_candidates_dict = get_llm_candidates(session, product_name)
    if not llm_candidates_dict:
        return None

    response = request_llm(product_name, candidates=llm_candidates_dict)
    if not response or not response.choices:
        raise ValueError("LLM returned empty response")

    content = response.choices[0].message.content
    if not content:
        raise ValueError("LLM returned empty content")

    match = CandidateMatch.model_validate_json(content)

    if match.product_id is None:
        return None

    if match.product_id not in llm_candidates_dict:
        raise ValueError("LLM returned an unknown product ID")

    if match.confidence < LLM_CONFIDENCE_THRESHOLD:
        return None

    return match.product_id
