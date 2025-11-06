"""Topic modeling and clustering."""
from typing import List, Optional, Tuple

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score

from radar.nlp.clean import clean_text
from radar.utils.log import get_logger

logger = get_logger(__name__)


class TopicModeler:
    """Topic modeling using TF-IDF + K-Means."""

    def __init__(
        self,
        n_topics: Optional[int] = None,
        max_features: int = 1000,
        min_df: int = 2,
        max_df: float = 0.8,
        ngram_range: Tuple[int, int] = (1, 3),
    ):
        """
        Initialize topic modeler.

        Args:
            n_topics: Number of topics (auto-detect if None)
            max_features: Maximum number of features for TF-IDF
            min_df: Minimum document frequency
            max_df: Maximum document frequency
            ngram_range: N-gram range for TF-IDF
        """
        self.n_topics = n_topics
        self.max_features = max_features
        self.min_df = min_df
        self.max_df = max_df
        self.ngram_range = ngram_range

        self.vectorizer = None
        self.kmeans = None
        self.labels_ = None
        self.cluster_centers_ = None

    def _find_optimal_k(
        self, X: np.ndarray, min_k: int = 5, max_k: int = 20
    ) -> int:
        """
        Find optimal number of clusters using silhouette score.

        Args:
            X: Feature matrix
            min_k: Minimum number of clusters
            max_k: Maximum number of clusters

        Returns:
            Optimal number of clusters
        """
        n_samples = X.shape[0]
        max_k = min(max_k, n_samples - 1)
        min_k = min(min_k, max_k)

        best_score = -1
        best_k = min_k

        for k in range(min_k, max_k + 1):
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            labels = kmeans.fit_predict(X)
            score = silhouette_score(X, labels)

            if score > best_score:
                best_score = score
                best_k = k

        logger.info(f"Optimal number of topics: {best_k} (silhouette: {best_score:.3f})")
        return best_k

    def fit(self, texts: List[str]) -> "TopicModeler":
        """
        Fit topic model on texts.

        Args:
            texts: List of texts

        Returns:
            Self
        """
        if not texts:
            raise ValueError("No texts provided")

        # Clean texts
        cleaned_texts = [clean_text(text) for text in texts]

        # Vectorize
        self.vectorizer = TfidfVectorizer(
            max_features=self.max_features,
            min_df=self.min_df,
            max_df=self.max_df,
            ngram_range=self.ngram_range,
            stop_words="english",  # TODO: multilingual stopwords
        )

        X = self.vectorizer.fit_transform(cleaned_texts)

        # Find optimal k if not specified
        if self.n_topics is None:
            self.n_topics = self._find_optimal_k(X.toarray())

        # Cluster
        self.kmeans = KMeans(n_clusters=self.n_topics, random_state=42, n_init=10)
        self.labels_ = self.kmeans.fit_predict(X)
        self.cluster_centers_ = self.kmeans.cluster_centers_

        return self

    def predict(self, texts: List[str]) -> np.ndarray:
        """
        Predict topic labels for new texts.

        Args:
            texts: List of texts

        Returns:
            Array of topic labels
        """
        if self.vectorizer is None or self.kmeans is None:
            raise ValueError("Model not fitted yet")

        cleaned_texts = [clean_text(text) for text in texts]
        X = self.vectorizer.transform(cleaned_texts)
        return self.kmeans.predict(X)

    def get_topic_keywords(
        self, topic_id: int, n_keywords: int = 10
    ) -> List[Tuple[str, float]]:
        """
        Get top keywords for a topic.

        Args:
            topic_id: Topic ID
            n_keywords: Number of keywords

        Returns:
            List of (keyword, score) tuples
        """
        if self.cluster_centers_ is None or self.vectorizer is None:
            return []

        # Get feature names
        feature_names = self.vectorizer.get_feature_names_out()

        # Get cluster center
        center = self.cluster_centers_[topic_id]

        # Get top features
        top_indices = center.argsort()[-n_keywords:][::-1]
        top_keywords = [(feature_names[i], center[i]) for i in top_indices]

        return top_keywords

    def get_all_topic_keywords(
        self, n_keywords: int = 10
    ) -> dict[int, List[Tuple[str, float]]]:
        """
        Get keywords for all topics.

        Args:
            n_keywords: Number of keywords per topic

        Returns:
            Dict mapping topic_id to list of (keyword, score) tuples
        """
        if self.n_topics is None:
            return {}

        return {
            topic_id: self.get_topic_keywords(topic_id, n_keywords)
            for topic_id in range(self.n_topics)
        }


def generate_topic_label(keywords: List[Tuple[str, float]]) -> str:
    """
    Generate human-readable label from topic keywords.

    Args:
        keywords: List of (keyword, score) tuples

    Returns:
        Topic label
    """
    if not keywords:
        return "Unknown"

    # Take top 3 keywords
    top_keywords = [kw for kw, _ in keywords[:3]]
    return " + ".join(top_keywords).title()
