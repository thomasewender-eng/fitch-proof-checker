import torch

print(torch.cuda.is_available())
print(torch.cuda.get_device_name(0))

print(torch.cuda.get_device_capability(0))

print(torch.cuda.get_device_capability(1))

print(torch.cuda.get_device_capability(2))
