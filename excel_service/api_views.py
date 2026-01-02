from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from .models import DataSet
from .serializers import DataSetSerializer
import pandas as pd

class DataSetListCreateView(generics.ListCreateAPIView):
    serializer_class = DataSetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return DataSet.objects.filter(user=self.request.user)

@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dataset_rows(request, pk):
    dataset = generics.get_object_or_404(DataSet, pk=pk, user=request.user)
    df = pd.read_excel(dataset.cleaned_file)
    limit = int(request.GET.get("limit", 100))
    data = df.head(limit).to_dict(orient="records")
    return Response({"rows": data})

@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dataset_summary(request, pk):
    dataset = generics.get_object_or_404(DataSet, pk=pk, user=request.user)
    return Response(dataset.schema or {})

@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def dataset_all_rows(request, pk):
    dataset = generics.get_object_or_404(DataSet, pk=pk, user=request.user)
    df = pd.read_excel(dataset.cleaned_file)
    data = df.to_dict(orient="records")
    return Response({"rows": data})
