# -*- coding: utf-8 -*-

from src.indicateurs.get_all_history.rules_copy import Scorer_rule_tendance, Scorer_rule_oscillateurs
from src.indicateurs.utils import aggregate_daily_data

class Scorer:

    def score(self, info_table):
        info_table = aggregate_daily_data(info_table)
        scorer_response = self.get_scorer_rule(info_table)
        return scorer_response

    def get_scorer_rule(self, info_table):
        tendance_rules = Scorer_rule_tendance()
        ret_tendance = tendance_rules.get_scorer_with_tendance_rules(info_table)

        oscillateurs_rules = Scorer_rule_oscillateurs()
        ret_oscillateurs = oscillateurs_rules.get_scorer_with_oscillateurs_rules(info_table)

        return ret_tendance | ret_oscillateurs