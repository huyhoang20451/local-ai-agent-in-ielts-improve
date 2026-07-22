from llama_cpp import Llama

llm = Llama(
      model_path=r"c:\Users\User\Downloads\Phi-4-mini-instruct.Q8_0.gguf",
      verbose=False,
      # n_gpu_layers=-1, # Uncomment to use GPU acceleration
      # seed=1337, # Uncomment to set a specific seed
      # n_ctx=2048, # Uncomment to increase the context window
)
prompt = "Q: What is the capital of France?\nA:"
output = llm(
      prompt, # Prompt
      max_tokens=32, # Generate up to 32 tokens, set to None to generate up to the end of the context window
      stop=["Q:"], # Stop generating just before the model would generate a new question
      echo=True # Echo the prompt so we can strip it from the returned text
) # Generate a completion, can also call create_completion
text = output["choices"][0]["text"]
print(text[len(prompt):].strip() if text.startswith(prompt) else text.strip())