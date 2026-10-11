import time
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
import re
import os
import json
from huggingface_hub import login

from sklearn.decomposition import TruncatedSVD
from logic.structuring import structure_requirement

def get_req_component(r) -> str:
    """Resolve requirement component/subsystem name with priority: component -> category -> file_name."""
    if isinstance(r, dict):
        return r.get("component") or r.get("category") or r.get("file_name") or ""
    return (
        getattr(r, "component", None)
        or getattr(r, "category", None)
        or getattr(r, "file_name", None)
        or ""
    )

_bert_model = None

def get_bert_model():
    global _bert_model
    if _bert_model is None:
        hf_token = os.getenv("HF_TOKEN")
        if hf_token:
            login(token=hf_token)
        
        _bert_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    return _bert_model

STOP_WORDS = {
    'и', 'в', 'во', 'не', 'что', 'он', 'на', 'я', 'с', 'со', 'как', 'а', 'то', 'все', 'она', 'так', 'его', 'но', 'да', 'ты', 'к', 'у', 'же', 'вы', 'за', 'бы', 'по', 'только', 'ее', 'мне', 'было', 'вот', 'от', 'меня', 'еще', 'нет', 'о', 'из', 'ему', 'теперь', 'когда', 'даже', 'ну', 'вдруг', 'ли', 'если', 'уже', 'или', 'ни', 'быть', 'был', 'него', 'до', 'вас', 'нибудь', 'опять', 'уж', 'вам', 'ведь', 'там', 'потом', 'себя', 'ничего', 'ей', 'может', 'они', 'тут', 'где', 'есть', 'надо', 'ней', 'для', 'мы', 'тебя', 'их', 'чем', 'была', 'сам', 'чтоб', 'без', 'будто', 'чего', 'раз', 'тоже', 'себе', 'под', 'будет', 'ж', 'тогда', 'кто', 'этот', 'того', 'потому', 'этого', 'какой', 'совсем', 'ним', 'здесь', 'этом', 'один', 'почти', 'мой', 'тем', 'чтобы',
    'і', 'та', 'у', 'в', 'не', 'що', 'на', 'також', 'для', 'за', 'до', 'як', 'про', 'це', 'при', 'від', 'але', 'все', 'чи', 'було', 'його', 'який', 'під', 'цього', 'через', 'хоча', 'після', 'цих', 'тому', 'проте', 'вона', 'ними', 'лише', 'може', 'коли', 'свої', 'він', 'саме', 'були', 'цьому', 'яка', 'які', 'яку', 'того', 'цієї', 'всі', 'був', 'навіть', 'має', 'вони', 'й', 'же', 'ж', 'ще', 'б', 'би', 'ні', 'ти', 'ми', 'ви', 'мене', 'мені', 'нам', 'вас', 'їх', 'їм', 'ними'
}

def preprocess_text(text, verbose=False):
    if verbose: print(f"  [Preprocess] Raw input: '{text}'")
    
    text_lower = text.lower()
    
    text_no_punct = re.sub(r'[^\w\s]', ' ', text_lower)
    if verbose: print(f"  [Preprocess] Step 1 (Lower + No Punct): '{text_no_punct}'")
    
    words = text_no_punct.split()
    if verbose: print(f"  [Preprocess] Step 2 (Tokens): {words}")
    
    filtered_words = []
    removed_words = []
    for w in words:
        if w in STOP_WORDS or len(w) <= 2:
            removed_words.append(w)
        else:
            filtered_words.append(w)
    
    if verbose: 
        print(f"  [Preprocess] Step 3 (Removed noise): {removed_words}")
        print(f"  [Preprocess] Step 3 (Useful tokens): {filtered_words}")
    
    stemmed = []
    for w in filtered_words:
        if len(w) <= 5:
            stemmed.append(w)
        else:
            w_stemmed = re.sub(r'(ий|ий|а|я|е|о|и|і|у|ю|ів|ов|ам|ами|ах|ого|ому|им|ними|ій)$', '', w)
            stemmed.append(w_stemmed[:6])
    
    if verbose: print(f"  [Preprocess] Final Encoded Stems: {stemmed}")
    return stemmed

def lexical_trace(reqs, threshold=0.1):
    print(f"\n{'#'*30}\n### EXHAUSTIVE LEXICAL TRACE START\n{'#'*30}")
    print(f"[Lexical] Requirements count: {len(reqs)}, threshold={threshold}")
    start_time = time.time()
    links = []
    
    processed_reqs = []
    for i, r in enumerate(reqs):
        print(f"[Lexical] Processing Requirement {i+1}/{len(reqs)} (ID: {r.id})")
        stems = preprocess_text(r.text, verbose=True)
        processed_reqs.append(set(stems))
    
    total_comparisons = 0
    print(f"\n[Lexical] Starting Comparison Loop (Total pairs to check: {len(reqs)*(len(reqs)-1)//2})")
    
    for i in range(len(reqs)):
        for j in range(i + 1, len(reqs)):
            total_comparisons += 1
            words_i = processed_reqs[i]
            words_j = processed_reqs[j]
            
            if not words_i or not words_j:
                print(f"  [Lexical] Skipping Pair ({i}, {j}): One side is empty after preprocessing")
                continue
                
            intersection = words_i.intersection(words_j)
            score = (2 * len(intersection)) / (len(words_i) + len(words_j))
            
            if score >= threshold:
                print(f"  [Lexical] MATCH FOUND!")
                print(f"    - Pair: Req[{i}] (ID:{reqs[i].id}) <-> Req[{j}] (ID:{reqs[j].id})")
                print(f"    - Score: {score:.4f} (Calculated as: 2 * {len(intersection)} / ({len(words_i)} + {len(words_j)}))")
                print(f"    - Shared Stems: {list(intersection)}")
                links.append({
                    "source_id": str(reqs[i].id),
                    "target_id": str(reqs[j].id),
                    "similarity_score": float(score),
                    "method": "Lexical"
                })
            elif score > 0:
                print(f"  [Lexical] Sub-threshold similarity: Pair ({i}, {j}) score={score:.4f} (Threshold={threshold})")

    execution_time = time.time() - start_time
    print(f"\n[Lexical] Trace Summary:")
    print(f"  - Total Comparisons: {total_comparisons}")
    print(f"  - Links Created: {len(links)}")
    print(f"  - Total Time: {execution_time:.4f}s")
    print(f"{'#'*30}\n")
    return links, execution_time

def tfidf_trace(reqs, threshold=0.1):
    print(f"\n{'#'*30}\n### EXHAUSTIVE TF-IDF TRACE START\n{'#'*30}")
    start_time = time.time()
    links = []
    
    texts = []
    for i, r in enumerate(reqs):
        print(f"[TF-IDF] Preprocessing Requirement {i+1}/{len(reqs)}")
        processed = preprocess_text(r.text, verbose=True)
        texts.append(" ".join(processed))

    print(f"\n[TF-IDF] Initializing Scikit-Learn TfidfVectorizer...")
    vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), min_df=1, token_pattern=None)
    
    try:
        print(f"[TF-IDF] Transforming texts into high-dimensional TF-IDF matrix...")
        tfidf_matrix = vectorizer.fit_transform(texts)
        vocab = vectorizer.vocabulary_
        feature_names = vectorizer.get_feature_names_out()
        
        print(f"  - Matrix Shape: {tfidf_matrix.shape} (Documents: {tfidf_matrix.shape[0]}, Dimensions/Vocabulary: {tfidf_matrix.shape[1]})")
        print(f"  - Non-zero elements: {tfidf_matrix.nnz}")
        sparsity = 1.0 - (tfidf_matrix.nnz / (tfidf_matrix.shape[0] * tfidf_matrix.shape[1]))
        print(f"  - Matrix Sparsity: {sparsity*100:.2f}%")

        for k in range(min(3, len(reqs))):
            print(f"\n[TF-IDF] Vector Breakdown for Req[{k}] (ID: {reqs[k].id}):")
            row = tfidf_matrix[k].toarray()[0]
            non_zero = np.nonzero(row)[0]
            weights = sorted([(feature_names[idx], row[idx]) for idx in non_zero], key=lambda x: x[1], reverse=True)
            print(f"  - Top 10 Feature Weights (N-grams):")
            for feat, w in weights[:10]:
                print(f"    '{feat}': {w:.4f}")

        print(f"\n[TF-IDF] Calculating Pairwise Cosine Similarity...")
        cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)
        
        match_count = 0
        for i in range(len(reqs)):
            for j in range(i + 1, len(reqs)):
                score = float(cosine_sim[i][j])
                if score >= threshold:
                    match_count += 1
                    print(f"  [TF-IDF] MATCH: Req[{i}] <-> Req[{j}] | Score: {score:.4f}")
                    links.append({
                        "source_id": str(reqs[i].id),
                        "target_id": str(reqs[j].id),
                        "similarity_score": score,
                        "method": "TF-IDF"
                    })
    except Exception as e:
        print(f"[TF-IDF] CRITICAL ERROR: {e}")
        return [], 0
                
    execution_time = time.time() - start_time
    print(f"\n[TF-IDF] Trace Summary:")
    print(f"  - Match Count: {match_count}")
    print(f"  - Total Time: {execution_time:.4f}s")
    print(f"{'#'*30}\n")
    return links, execution_time

def lsa_trace(reqs, threshold=0.1):
    print(f"\n{'#'*30}\n### EXHAUSTIVE LSA TRACE START\n{'#'*30}")
    print(f"[LSA] Requirements count: {len(reqs)}, threshold={threshold}")
    start_time = time.time()
    links = []
    
    texts = []
    for i, r in enumerate(reqs):
        print(f"[LSA] Preprocessing Requirement {i+1}/{len(reqs)} (ID: {r.id})")
        processed = preprocess_text(r.text, verbose=True)
        texts.append(" ".join(processed))
    
    vectorizer = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5))
    
    try:
        print(f"\n[LSA] Step 1: Generating Base TF-IDF Matrix...")
        tfidf_matrix = vectorizer.fit_transform(texts)
        n_features = tfidf_matrix.shape[1]
        n_samples = tfidf_matrix.shape[0]
        
        print(f"  - Initial TF-IDF Matrix Shape: {tfidf_matrix.shape}")
        
        n_components = min(100, n_features - 1, n_samples - 1)
        if n_components < 1:
            print("[LSA] WARNING: Dataset too small for SVD. Falling back to TF-IDF logic.")
            return tfidf_trace(reqs, threshold)
            
        print(f"[LSA] Step 2: Applying Truncated SVD (Latent Semantic Analysis)")
        print(f"  - Goal: Reduce {n_features} features to {n_components} latent 'topics'")
        
        svd = TruncatedSVD(n_components=n_components, random_state=42)
        lsa_matrix = svd.fit_transform(tfidf_matrix)
        
        print(f"  - SVD Singular Values (Top 5): {svd.singular_values_[:5].tolist()}")
        print(f"  - Explained Variance Ratio (Sum): {np.sum(svd.explained_variance_ratio_):.4f}")
        
        print(f"\n[LSA] Encoded Latent Representation (Req 0):")
        print(f"  - Dense Vector (First 15 dimensions):")
        print(f"    {lsa_matrix[0][:15].tolist()}")
        
        print(f"\n[LSA] Step 3: Calculating Latent Concept Similarity...")
        cosine_sim = cosine_similarity(lsa_matrix, lsa_matrix)
        
        match_count = 0
        for i in range(len(reqs)):
            for j in range(i + 1, len(reqs)):
                score = float(cosine_sim[i][j])
                score = max(0.0, min(1.0, score))
                if score >= threshold:
                    match_count += 1
                    print(f"  [LSA] MATCH: Req[{i}] <-> Req[{j}] | Concept Similarity: {score:.4f}")
                    links.append({
                        "source_id": str(reqs[i].id),
                        "target_id": str(reqs[j].id),
                        "similarity_score": score,
                        "method": "LSA"
                    })
    except Exception as e:
        print(f"[LSA] CRITICAL FAILURE: {e}")
        import traceback
        traceback.print_exc()
        return [], 0
                
    execution_time = time.time() - start_time
    print(f"\n[LSA] Trace Summary:")
    print(f"  - Matches identified: {match_count}")
    print(f"  - Total Execution Time: {execution_time:.4f}s")
    print(f"{'#'*30}\n")
    return links, execution_time

def bert_trace(reqs, threshold=0.3):
    print(f"\n{'#'*30}\n### EXHAUSTIVE BERT TRACE START\n{'#'*30}")
    print(f"[BERT] Requirements count: {len(reqs)}, threshold={threshold}")
    start_time = time.time()
    links = []
    
    texts = [r.text for r in reqs]
    print(f"[BERT] Loading Pre-trained Transformer Model...")
    model = get_bert_model()
    
    print(f"\n[BERT] Step 1: Tokenization Phase (WordPiece/SentencePiece)")
    for i, text in enumerate(texts):
        tokens = model.tokenizer.tokenize(text)
        print(f"  - Req[{i}] Tokens: {tokens}")

    print(f"\n[BERT] Step 2: Generating Embeddings (Running Neural Network inference)...")
    enc_start = time.time()
    embeddings = model.encode(texts)
    enc_time = time.time() - enc_start
    
    print(f"  - Inference complete in {enc_time:.4f}s")
    print(f"  - Embedding Matrix Shape: {embeddings.shape} (Densely packed semantic features)")
    
    for k in range(min(2, len(reqs))):
        print(f"\n[BERT] Vector Analysis for Req[{k}]:")
        print(f"  - Mean Intensity: {np.mean(embeddings[k]):.6f}")
        print(f"  - Std Dev: {np.std(embeddings[k]):.6f}")
        print(f"  - First 15 dimensions: {embeddings[k][:15].tolist()}...")

    print(f"\n[BERT] Step 3: Calculating Semantic Cosine Similarity Matrix...")
    cosine_sim = cosine_similarity(embeddings, embeddings)
    
    total_pairs = len(reqs) * (len(reqs) - 1) // 2
    print(f"[BERT] Comparing {total_pairs} pairs...")
    
    for i in range(len(reqs)):
        for j in range(i + 1, len(reqs)):
            score = float(cosine_sim[i][j])
            if score >= threshold:
                print(f"  [BERT] MATCH FOUND!")
                print(f"    - Req[{i}] <-> Req[{j}] | Semantic Score: {score:.4f}")
                links.append({
                    "source_id": str(reqs[i].id),
                    "target_id": str(reqs[j].id),
                    "similarity_score": score,
                    "method": "BERT"
                })
            elif score > 0.1: 
                print(f"  [BERT] Weak semantic link: Req[{i}] <-> Req[{j}] | Score: {score:.4f} (Threshold={threshold})")
                
    execution_time = time.time() - start_time
    print(f"\n[BERT] Trace Summary:")
    print(f"  - Total Links identified: {len(links)}")
    print(f"  - Neural Inference Time: {enc_time:.4f}s")
    print(f"  - Total Pipeline Time: {execution_time:.4f}s")
    print(f"{'#'*30}\n")
    return links, execution_time

def structural_trace(reqs, threshold=0.3):
    print(f"\n{'#'*30}\n### STRUCTURAL AOC TRACE START\n{'#'*30}")
    start_time = time.time()
    links = []
    
    n = len(reqs)
    if n < 2: return links, 0
    
    model = get_bert_model()
    actions, objects, conditions = [], [], []
    for r in reqs:
        sd = {}
        if r.structured_data:
            try: sd = json.loads(r.structured_data)
            except: pass
        actions.append(sd.get('action', '') or '')
        objects.append(sd.get('object', '') or '')
        conditions.append(sd.get('condition', '') or '')

    all_fields = actions + objects + conditions
    all_emb = model.encode(all_fields, show_progress_bar=False)
    act_emb = all_emb[:n]
    obj_emb = all_emb[n:2*n]
    cond_emb = all_emb[2*n:]

    sim_act = cosine_similarity(act_emb)
    sim_obj = cosine_similarity(obj_emb)
    m_ac = cosine_similarity(act_emb, cond_emb)
    sim_a_c = np.maximum(m_ac, m_ac.T)

    comp_bound = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if get_req_component(reqs[i]) == get_req_component(reqs[j]):
                comp_bound[i, j] = 1.0
            else:
                comp_bound[i, j] = 0.85 if sim_obj[i, j] >= 0.48 else 0.15

    scores = comp_bound * (0.45 * sim_obj + 0.35 * sim_a_c + 0.20 * sim_act)

    match_count = 0
    for i in range(n):
        for j in range(i + 1, n):
            score = float(scores[i][j])
            if score >= threshold:
                match_count += 1
                links.append({
                    "source_id": str(reqs[i].id),
                    "target_id": str(reqs[j].id),
                    "similarity_score": score,
                    "method": "Structural (AOC)"
                })
                
    execution_time = time.time() - start_time
    print(f"[Structural] Matches found: {match_count}")
    return links, execution_time

def structural_rae_trace(reqs, threshold=0.3):
    print(f"\n{'#'*30}\n### STRUCTURAL RAE TRACE START\n{'#'*30}")
    start_time = time.time()
    links = []
    
    n = len(reqs)
    if n < 2: return links, 0
    
    model = get_bert_model()
    roles, actions, entities = [], [], []
    for r in reqs:
        sd = {}
        if r.structured_data:
            try: sd = json.loads(r.structured_data)
            except: pass
        roles.append(sd.get('role', '') or '')
        actions.append(sd.get('action', '') or '')
        entities.append(sd.get('entity', '') or '')

    all_fields = roles + actions + entities
    all_emb = model.encode(all_fields, show_progress_bar=False)
    role_emb = all_emb[:n]
    act_emb = all_emb[n:2*n]
    ent_emb = all_emb[2*n:]

    sim_role = cosine_similarity(role_emb)
    sim_act = cosine_similarity(act_emb)
    sim_ent = cosine_similarity(ent_emb)

    comp_bound = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if get_req_component(reqs[i]) == get_req_component(reqs[j]):
                comp_bound[i, j] = 1.0
            else:
                comp_bound[i, j] = 0.80 if sim_ent[i, j] >= 0.48 else 0.15

    scores = comp_bound * (0.50 * sim_ent + 0.35 * sim_act + 0.15 * sim_role)

    match_count = 0
    for i in range(n):
        for j in range(i + 1, n):
            score = float(scores[i][j])
            if score >= threshold:
                match_count += 1
                links.append({
                    "source_id": str(reqs[i].id),
                    "target_id": str(reqs[j].id),
                    "similarity_score": score,
                    "method": "Structural (RAE)"
                })
                
    execution_time = time.time() - start_time
    print(f"[Structural RAE] Matches found: {match_count}")
    return links, execution_time

def hybrid_trace(reqs, threshold=0.4, alpha=0.6):
    """
    Hybrid method: alpha * BERT + (1-alpha) * Structural AOC
    """
    print(f"\n{'#'*30}\n### HYBRID (SEMANTIC+STRUCTURAL) TRACE START\n{'#'*30}")
    start_time = time.time()
    links = []
    
    n = len(reqs)
    if n < 2: return links, 0
    
    model = get_bert_model()
    corpus = [r.text for r in reqs]
    actions, objects, conditions = [], [], []
    for r in reqs:
        sd = {}
        if r.structured_data:
            try: sd = json.loads(r.structured_data)
            except: pass
        actions.append(sd.get('action', '') or '')
        objects.append(sd.get('object', '') or '')
        conditions.append(sd.get('condition', '') or '')

    all_texts = corpus + actions + objects + conditions
    all_emb = model.encode(all_texts, show_progress_bar=False)

    text_emb = all_emb[:n]
    act_emb = all_emb[n:2*n]
    obj_emb = all_emb[2*n:3*n]
    cond_emb = all_emb[3*n:]

    sim_txt = cosine_similarity(text_emb)
    sim_obj = cosine_similarity(obj_emb)
    sim_act = cosine_similarity(act_emb)
    m_ac = cosine_similarity(act_emb, cond_emb)
    sim_a_c = np.maximum(m_ac, m_ac.T)

    comp_bound = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if get_req_component(reqs[i]) == get_req_component(reqs[j]):
                comp_bound[i, j] = 1.0
            else:
                comp_bound[i, j] = 0.85 if sim_obj[i, j] >= 0.48 else 0.15

    struct_sim = comp_bound * (0.45 * sim_obj + 0.35 * sim_a_c + 0.20 * sim_act)
    final_scores = alpha * sim_txt + (1.0 - alpha) * struct_sim
    
    match_count = 0
    for i in range(n):
        for j in range(i + 1, n):
            score = float(final_scores[i][j])
            
            if score >= threshold:
                match_count += 1
                links.append({
                    "source_id": str(reqs[i].id),
                    "target_id": str(reqs[j].id),
                    "similarity_score": score,
                    "method": "Hybrid (BERT+AOC)"
                })
                
    execution_time = time.time() - start_time
    print(f"[Hybrid] Matches found: {match_count}")
    return links, execution_time

