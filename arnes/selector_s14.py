# -*- coding: utf-8 -*-
"""Selector abierto para el Best-of-N del S14 (L7): un modelo de recompensa local que puntua (prompt, respuesta).

Por defecto Skywork/Skywork-Reward-V2-Qwen3-1.7B (Apache-2.0), con el uso de su card: AutoModelForSequenceClassification
con una salida, plantilla de chat del tokenizador, sin BOS duplicado, puntaje = logits[0][0]. Corre en el venv rag312.
"""
import os


class Selector:
    def __init__(self, nombre="Skywork/Skywork-Reward-V2-Qwen3-1.7B", max_tokens=8192):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(nombre)
        self.m = AutoModelForSequenceClassification.from_pretrained(nombre, dtype=torch.bfloat16, num_labels=1,
                                                                    attn_implementation="sdpa").to("cuda").eval()
        self.max_tokens = max_tokens
        self.nombre = nombre

    def puntuar(self, mensajes, respuesta):
        conv = [{"role": m["role"], "content": m["content"]} for m in mensajes if m["role"] in ("system", "user", "assistant")]
        conv = conv + [{"role": "assistant", "content": respuesta}]
        txt = self.tok.apply_chat_template(conv, tokenize=False)
        if self.tok.bos_token and txt.startswith(self.tok.bos_token):
            txt = txt[len(self.tok.bos_token):]
        ids = self.tok(txt, return_tensors="pt", truncation=True, max_length=self.max_tokens).to("cuda")
        with self.torch.no_grad():
            return float(self.m(**ids).logits[0][0].item())
