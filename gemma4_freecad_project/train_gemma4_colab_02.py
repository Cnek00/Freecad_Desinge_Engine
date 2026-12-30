# Colab kurulumu:
# !pip install --upgrade unsloth trl datasets

import torch
from datasets import load_dataset
from unsloth import FastLanguageModel
from unsloth.chat_templates import get_chat_template, train_on_responses_only
from trl import SFTTrainer, SFTConfig

MODEL_ID = "unsloth/gemma-4-12b-it-unsloth-bnb-4bit"
MAX_SEQ_LENGTH = 3072

model, tokenizer = FastLanguageModel.from_pretrained(
    model_name=MODEL_ID,
    max_seq_length=MAX_SEQ_LENGTH,
    load_in_4bit=True,
    dtype=None,
)

# Sadece metin/kod eğitimi için görsel katmanları dondurarak VRAM tasarrufu sağla
model = FastLanguageModel.get_peft_model(
    model,
    r=32,
    lora_alpha=64,
    lora_dropout=0.05,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    finetune_vision_layers=False,
    use_gradient_checkpointing="unsloth",
    random_state=42,
)

tokenizer = get_chat_template(tokenizer, chat_template="gemma-4")

def formatting_prompts_func(examples):
    texts = [
        tokenizer.apply_chat_template(convo, tokenize=False, add_generation_prompt=False)
        for convo in examples["messages"]
    ]
    return {"text": texts}

dataset = load_dataset("json", data_files={"train": "/content/drive/MyDrive/train_3k.jsonl",
                                           "validation": "/content/drive/MyDrive/val_150.jsonl"})
dataset = dataset.map(formatting_prompts_func, batched=True)

trainer = SFTTrainer(
    model=model,
    tokenizer=tokenizer,
    train_dataset=dataset["train"],
    eval_dataset=dataset["validation"],
    args=SFTConfig(
        dataset_text_field="text",
        max_seq_length=MAX_SEQ_LENGTH,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=8,
        warmup_ratio=0.03,
        num_train_epochs=2,
        learning_rate=2e-4,
        fp16=not torch.cuda.is_bf16_supported(),
        bf16=torch.cuda.is_bf16_supported(),
        logging_steps=10,
        eval_strategy="steps",
        eval_steps=50,
        save_strategy="steps",
        save_steps=50,
        output_dir="/content/drive/MyDrive/gemma4_freecad_ckpt",
        optim="adamw_8bit",
        lr_scheduler_type="cosine",
        seed=42,
    ),
)

# Sadece asistan yanıtları üzerinden loss hesapla
trainer = train_on_responses_only(
    trainer,
    instruction_part="<|turn>user\n",
    response_part="<|turn>model\n",
)

trainer.train()

# MacBook Air M4 (16GB) için Q4_K_M GGUF dışa aktarımı
model.save_pretrained_gguf(
    "/content/drive/MyDrive/gemma4_12b_freecad_gguf",
    tokenizer,
    quantization_method="q4_k_m",
)
print("[✓] Eğitim ve GGUF dışa aktarımı tamamlandı.")